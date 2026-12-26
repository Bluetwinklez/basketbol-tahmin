"""Gelecek maçlar için kazanma olasılığı, skor, fark ve toplam tahmini.

Yalnızca tahmin anından önce oynanmış maçlar kullanılır. Elo parametreleri ve EWMA
azalması backtest'in o lig için en son seçtiği değerlerdir (docs/kanit/parametreler.json).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
from .ozellik import build_features, select_columns, FEATURES
from .kutu_ozellik import kutu_ozellikleri, yukle, KUTU_FEATURES, KUTU_LIGLERI
from .eksik_ozellik import eksik_ozellikleri, rapor_eslestir, EKSIK_FEATURES, EKSIK_LIGLERI, yukle as eksik_yukle
from .model import fit_predict, regression
from .takim_ad import coz
from .veri.asia import CODES as ASIA_CODES,NAMES as ASIA_NAMES

Z80 = norm.ppf(.9)  # %80 aralığın yarı genişliği (standart sapma cinsinden)
MODELLER = ('logistic', 'mov_elo', 'skor', 'topluluk', 'hist_gradient_boosting')
LIGLER = ('E', 'U', 'NBA', 'NBL', 'CBA','ECW','FEC','VTB','ABA','UKR','TR_BSL','ARG_LNB',*ASIA_CODES)
LIG_ADI = {'E': 'EuroLeague', 'U': 'EuroCup', 'NBA': 'NBA', 'NBL': 'Avustralya NBL','CBA':'Chinese CBA',
           'ECW':'EuroCup Women','FEC':'FIBA Europe Cup','VTB':'VTB United League','ABA':'ABA League','UKR':'Ukraine SuperLeague','TR_BSL':'Turkish BSL'}
LIG_ADI.update(ASIA_NAMES)
LIG_ADI['ARG_LNB'] = 'Argentina Liga Nacional'


def sezon_adi(tarih):
    yil = tarih.year if tarih.month >= 7 else tarih.year - 1
    return f'{yil}-{str(yil + 1)[-2:]}'


def _son(kayitlar):
    return sorted(kayitlar, key=lambda r: r['sezon'])[-1] if kayitlar else None


def parametreler(lig, yol='docs/kanit/parametreler.json', sezon=None):
    if str(yol)=='docs/kanit/parametreler.json':
        from .artifacts import require_verified_path
        yol=require_verified_path('parametreler.json')
    kayitlar = [r for r in json.loads(Path(yol).read_text('utf8')) if r.get('lig') == lig]
    if sezon is not None:
        kayitlar = [r for r in kayitlar if r['sezon'] <= sezon]
    mov = _son([r for r in kayitlar if r.get('model') == 'mov'])
    if not mov:
        raise ValueError(f'{lig} için doğrulanmış parametre yok; önce "python -m bbtahmin backtest" çalıştırın')
    ewma = _son([r for r in kayitlar if r.get('model') == 'ewma'])
    return mov, (ewma['alpha'] if ewma else .2)


def en_iyi_model(lig, yol='docs/kanit/toplam.csv', sezon=None):
    """Backtest'te o ligde en düşük log loss'u veren model."""
    if str(yol)=='docs/kanit/toplam.csv':
        # Derive choices from checksummed metrics, never an unsigned aggregate
        # or legacy participation-enhanced evaluation after an integrity failure.
        from .artifacts import require_verified_path
        metrics=pd.read_csv(require_verified_path('metrikler.csv'))
        metrics=metrics[(metrics.lig==lig) & metrics.model.isin(MODELLER)]
        if sezon is not None:
            metrics=metrics[metrics.sezon<sezon]
        if metrics.empty:
            return 'mov_elo'
        losses=metrics.assign(weighted=metrics.log_loss*metrics.n).groupby('model')[['weighted','n']].sum()
        return (losses.weighted/losses.n).idxmin()
    try:
        if sezon is not None:
            # Aggregate test results may include the target season. Model choice
            # for a historical query can use only earlier completed seasons.
            metrics = pd.read_csv(Path(yol).with_name('metrikler.csv'))
            metrics = metrics[(metrics.lig == lig) & (metrics.sezon < sezon) & metrics.model.isin(MODELLER)]
            if metrics.empty:
                return 'mov_elo'
            losses = metrics.assign(weighted=metrics.log_loss * metrics.n).groupby('model')[['weighted','n']].sum()
            return (losses.weighted / losses.n).idxmin()
        t = pd.read_csv(yol)
        t = t[(t.lig == lig) & t.model.isin(MODELLER)]
        return t.sort_values('log_loss').iloc[0].model if len(t) else 'topluluk'
    except (OSError, KeyError):
        return 'mov_elo' if sezon is not None else 'topluluk'


def harman(t, yol='docs/kanit/harman.json'):
    """Oran verilmişse piyasa ve model olasılığının backtest'te öğrenilen birleşimi; yoksa None."""
    if t.get('piyasa_ev') is None:
        return None
    try:
        kayit = json.loads(Path(yol).read_text('utf8'))[t['lig']][t['model']]
    except (OSError, KeyError, ValueError):
        return None
    a, bm, bp = kayit['katsayi']
    logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / np.clip(1 - p, 1e-6, 1 - 1e-6))
    return float(1 / (1 + np.exp(-(a + bm * logit(t['piyasa_ev']) + bp * logit(t['ev_kazanir'])))))


def aktif_kodlar(gecmis, lig, tarih, gun=400):
    """Son `gun` günde o ligde oynamış takımlar. Ligden ayrılmış takım (ör. 2022'den beri
    EuroLeague'de olmayan Zenit) eski reytingiyle tahmin edilmesin diye eşleşmez."""
    son = gecmis[(gecmis.lig == lig) & (gecmis.tarih_utc >= tarih - pd.Timedelta(days=gun))
                 & (gecmis.tarih_utc < tarih)]
    return set(son.ev) | set(son.dep)


def lig_bul(ev, dep, gecmis, tarih):
    """Lig verilmediyse iki takımın da bulunduğu ligi seçer (EuroLeague önce)."""
    hatalar = []
    for lig in LIGLER:
        kodlar = aktif_kodlar(gecmis, lig, tarih)
        try:
            return lig, coz(lig, ev, kodlar), coz(lig, dep, kodlar)
        except ValueError as e:
            hatalar.append(f'{LIG_ADI[lig]}: {e}')
    raise ValueError('Takımlar desteklenen liglerde bulunamadı (EuroLeague, EuroCup, NBA).\n  ' + '\n  '.join(hatalar))


def _tahmin_et(lig, eslesmeler, tarih, veri='data/maclar.parquet', rapor=None, adaptive_form=False, *, as_of=None):
    """eslesmeler: [(ev_kodu, dep_kodu)]. rapor: NBA sakatlık raporu (Out oyuncuları eksik sayılır)."""
    tarih = pd.Timestamp(tarih)
    tarih = tarih.tz_localize('Europe/Istanbul') if tarih.tzinfo is None else tarih
    tarih = tarih.tz_convert('UTC')
    if lig in ('ABA','UKR','TR_BSL','ARG_LNB'):
        if adaptive_form:raise ValueError(f'{lig} uses its own preceding-season policy')
        from .regional_model import predict
        return [predict(lig,ev,dep,tarih) for ev,dep in eslesmeler]
    if lig in ASIA_CODES:
        from .asia_model import predict
        return [predict(lig,ev,dep,tarih) for ev,dep in eslesmeler]
    if lig=='CBA':
        from .cba_model import predict
        return [predict(ev,dep,tarih) for ev,dep in eslesmeler]
    if lig in ('ECW','FEC','VTB'):
        if adaptive_form:
            from .adaptive import predict
        else:
            from .competition_model import predict
        return [predict(lig,ev,dep,tarih) for ev,dep in eslesmeler]
    from .runtime_history import load as load_history
    gecmis = load_history(veri, as_of=as_of)
    history_day = min(tarih, as_of).floor('D') if as_of is not None else tarih.floor('D')
    gecmis = gecmis[(gecmis.lig == lig) & (gecmis.ev_skor > 0) & (gecmis.dep_skor > 0)
                    & (gecmis.tarih_utc < history_day)].copy()
    mov, alpha = parametreler(lig, sezon=sezon_adi(tarih))
    sorgular = pd.DataFrame([dict(mac_id=f'SORGU_{i}', lig=lig, sezon=sezon_adi(tarih), tarih_utc=tarih,
                                  ev=ev, dep=dep, ev_skor=np.nan, dep_skor=np.nan, tarafsiz_saha=False)
                             for i, (ev, dep) in enumerate(eslesmeler)])
    hepsi = pd.concat([gecmis, sorgular], ignore_index=True)
    hepsi['tarih_utc'] = pd.to_datetime(hepsi.tarih_utc, utc=True)
    hepsi = hepsi.sort_values(['tarih_utc', 'mac_id']).reset_index(drop=True)
    x = build_features(hepsi, k=mov['k'], advantage=mov['home_advantage'], shrink=mov['shrink'],
                       alpha=alpha, mov=True)
    cols = list(FEATURES)
    x = x.reset_index(drop=True)
    kutu, oyuncular = yukle() if lig in KUTU_LIGLERI else (None,None)
    if kutu is not None and lig in KUTU_LIGLERI and kutu.mac_id.str.startswith(lig).any():
        kf = kutu_ozellikleri(hepsi, kutu, oyuncular).set_index('mac_id').loc[hepsi.mac_id].reset_index(drop=True)
        x = pd.concat([x, kf[KUTU_FEATURES]], axis=1)
        cols += KUTU_FEATURES
    oyuncu_mac = eksik_yukle() if lig in EKSIK_LIGLERI else None
    eksik_bilgi = {}
    if oyuncu_mac is not None and lig in EKSIK_LIGLERI:
        sorgu_eksik = {}
        for i, (ev, dep) in enumerate(eslesmeler):
            kume, eslesmeyen = rapor_eslestir(rapor, oyuncu_mac, [ev, dep])
            sorgu_eksik[f'SORGU_{i}'] = kume
            eksik_bilgi[i] = eslesmeyen
        ef = eksik_ozellikleri(hepsi, oyuncu_mac, sorgu_eksik).set_index('mac_id').loc[hepsi.mac_id].reset_index(drop=True)
        x = pd.concat([x, ef[EKSIK_FEATURES]], axis=1)
        cols += EKSIK_FEATURES
    sorgu = hepsi.mac_id.str.startswith('SORGU_').to_numpy()
    y = (hepsi.ev_skor > hepsi.dep_skor).fillna(False).to_numpy(dtype=int)
    fark = (hepsi.ev_skor - hepsi.dep_skor).fillna(0).to_numpy(dtype=float)
    toplam = (hepsi.ev_skor + hepsi.dep_skor).fillna(0).to_numpy(dtype=float)
    # Doğrulama: en az 150 maçı olan son tamamlanmış sezon (süren sezonun ilk haftaları kalibrasyon için az).
    sayim = hepsi[~sorgu].sezon.value_counts()
    tam = sorted(s for s, n in sayim.items() if n >= 150 and s != sezon_adi(tarih))
    if not tam:
        raise ValueError(f'{lig}: kalibrasyon için tamamlanmış sezon yok')
    dogrulama = (hepsi.sezon == tam[-1]).to_numpy() & ~sorgu
    # Current-season results must not train a model whose calibration holdout
    # is the preceding season. Match the chronological backtest split.
    egitim = (hepsi.sezon < tam[-1]).to_numpy() & ~sorgu
    cols = select_columns(x, fark, egitim, dogrulama, cols)
    p_log, _ = fit_predict('logistic', x, y, egitim, dogrulama, sorgu, cols)
    p_hgb, _ = fit_predict('hist_gradient_boosting', x, y, egitim, dogrulama, sorgu, cols)
    pm, rm = regression(x, fark, egitim, dogrulama, sorgu, cols)
    pt, rt = regression(x, toplam, egitim, dogrulama, sorgu, cols)
    pt = pt + rt['residual_mean']  # skor seviyesi artışı için doğrulama sezonu sapma düzeltmesi
    sm, st = max(rm['residual_sigma'], 1e-6), max(rt['residual_sigma'], 1e-6)
    olasilik = {'logistic': p_log, 'hist_gradient_boosting': p_hgb,
                'mov_elo': x.loc[sorgu, 'elo_p'].to_numpy(), 'skor': norm.cdf(pm / sm)}
    olasilik['topluluk'] = np.mean([olasilik['logistic'], olasilik['mov_elo'], olasilik['skor']], axis=0)
    secilen = en_iyi_model(lig, sezon=sezon_adi(tarih))
    # Uzatma olasılığı: normal süre farkının 0 olma yoğunluğu, ligin geçmiş uzatma oranına ölçeklenir.
    # Ölçek için tüm maçların fark dağılımı kullanılır (tahmin ve artık dağılımlarının toplamı).
    gecmis_fark = fark[~sorgu]
    uz_orani = float(hepsi.loc[~sorgu, 'uzatma'].fillna(False).astype(bool).mean()) if 'uzatma' in hepsi else 0.
    olcek = uz_orani / max(norm.pdf(0, gecmis_fark.mean(), gecmis_fark.std()), 1e-9)
    mac_sayisi = pd.concat([gecmis.ev, gecmis.dep]).value_counts()
    # Sorgular sıralamada yer değiştirebilir (SORGU_10 < SORGU_2); konumu kimlikten bul.
    sira = list(hepsi.loc[sorgu, 'mac_id'])
    sonuc = []
    from .artifacts import status
    artifact_status=status(dataset=veri)
    from .runtime_history import PATH as overlay_path
    if lig=='E' and str(veri)=='data/maclar.parquet' and overlay_path.exists():
        import hashlib
        artifact_status.update(runtime_overlay_sha256=hashlib.sha256(overlay_path.read_bytes()).hexdigest(),
            dataset_matches_evaluation=False,runtime_overlay=True)
    for n, (ev, dep) in enumerate(eslesmeler):
        i = sira.index(f'SORGU_{n}')
        p = float(olasilik[secilen][i])
        sonuc.append(dict(
            lig=lig, ev=ev, dep=dep, tarih_utc=tarih.isoformat(), model=secilen,
            ev_kazanir=p, ev_skor=float((pt[i] + pm[i]) / 2), dep_skor=float((pt[i] - pm[i]) / 2),
            fark=float(pm[i]), fark_80=(float(pm[i] - Z80 * sm), float(pm[i] + Z80 * sm)),
            toplam=float(pt[i]), toplam_80=(float(pt[i] - Z80 * st), float(pt[i] + Z80 * st)),
            tum_modeller={k: float(v[i]) for k, v in olasilik.items()},
            artifact_status=artifact_status,
            uzatma=float(np.clip(olcek * norm.pdf(0, pm[i], sm), 0, .5)),
            eksik_dk=(float(x.loc[np.flatnonzero(sorgu)[i], 'eksik_dk_diff']) * 48) if 'eksik_dk_diff' in x else None,
            eksik_eslesmeyen=eksik_bilgi.get(n, []),
            az_veri=[t for t in (ev, dep) if mac_sayisi.get(t, 0) < 10]))
    return sonuc


def tahmin_et(lig, eslesmeler, tarih, veri='data/maclar.parquet', rapor=None, adaptive_form=False, hierarchical=False, *, as_of=None):
    cutoff = None
    if lig == 'E':
        from .quality import timestamp
        tip = pd.Timestamp(tarih)
        tip = tip.tz_localize('Europe/Istanbul') if tip.tzinfo is None else tip.tz_convert('UTC')
        cutoff = min(tip, pd.Timestamp.now(tz='UTC'))
        if as_of is not None:
            cutoff = min(cutoff, timestamp(as_of))
    if hierarchical:
        if lig!='ECW' or adaptive_form:raise ValueError('Hierarchical research requires ECW and cannot combine with adaptive form')
        from .hierarchical import predict
        date=pd.Timestamp(tarih)
        date=(date.tz_localize('Europe/Istanbul') if date.tzinfo is None else date).tz_convert('UTC')
        results=[predict(h,a,date) for h,a in eslesmeler]
    else:
        results=_tahmin_et(lig,eslesmeler,tarih,veri,rapor,adaptive_form,as_of=cutoff)
    from .quality import assess
    path=('data/cba_games.parquet' if lig=='CBA' else
          f'data/asia/{lig}.parquet' if lig in ASIA_CODES else
          f'data/competitions/{lig}.parquet' if lig in ('ECW','FEC','VTB','ABA','UKR','TR_BSL','ARG_LNB') else veri)
    from .runtime_history import load as load_history
    history=load_history(path,as_of=cutoff)
    for result in results:
        result['data_quality']=assess(result,history,now=cutoff)
        result['recommendation_validated']=False
        result['selection_eligible']=result['data_quality']['diagnostic_gate_passed']
    return results


def alt_ust(t, cizgi):
    """Verilen toplam çizgisi için üst olasılığı (normal dağılım, %80 aralıktan sapma geri çıkarılır)."""
    sigma = (t['toplam_80'][1] - t['toplam']) / Z80
    return float(1 - norm.cdf((cizgi - t['toplam']) / sigma))


def yazdir(sonuclar, gosterim=None):
    for t in sonuclar:
        ev, dep = (gosterim or {}).get(t['ev'], t['ev']), (gosterim or {}).get(t['dep'], t['dep'])
        p = t['ev_kazanir']
        favori, fp = (ev, p) if p >= .5 else (dep, 1 - p)
        print(f"\n{LIG_ADI[t['lig']]}: {ev} – {dep}")
        print(f"  Kazanan:  {favori} %{fp * 100:.1f}   (ev %{p * 100:.1f} / dep %{(1 - p) * 100:.1f}, model: {t['model']})")
        if 'secildi' in t:
            print(f"  Güven eşiği: %{t['guven_esigi']*100:.0f} — {'geçti' if t['secildi'] else 'eşik altında'}")
        print(f"  Skor:     {t['ev_skor']:.0f} – {t['dep_skor']:.0f}")
        print(f"  Fark:     {t['fark']:+.1f}  (%80 aralık {t['fark_80'][0]:+.0f} … {t['fark_80'][1]:+.0f})")
        print(f"  Toplam:   {t['toplam']:.1f}  (%80 aralık {t['toplam_80'][0]:.0f} … {t['toplam_80'][1]:.0f})")
        if t.get('uzatma') is not None:
            print(f"  Uzatma:   %{t['uzatma'] * 100:.1f}")
        if t.get('piyasa_ev') is not None:
            pe = t['piyasa_ev']
            print(f"  Piyasa:   ev %{pe * 100:.1f} / dep %{(1 - pe) * 100:.1f}  (oranlar {t['oran_ev']} / {t['oran_dep']}, marj çıkarıldı)")
            if t.get('birlesik_ev') is not None:
                be = t['birlesik_ev']
                print(f"  Birleşik: ev %{be * 100:.1f} / dep %{(1 - be) * 100:.1f}  (piyasa %90 + model %10)")
        if t.get('harman_ev') is not None:
            ph = t['harman_ev']
            print(f"  Harman:   ev %{ph * 100:.1f} / dep %{(1 - ph) * 100:.1f}  (geçmiş NBA kapanış oranlarıyla öğrenilen piyasa + model)")
        if t.get('eksik_dk') is not None:
            print(f"  Eksik etkisi: ev − dep eksik dakika farkı {t['eksik_dk']:+.0f} dk (modele dahil)")
        for kod in (t['ev'], t['dep']):
            eksik = [f"{o['oyuncu']} ({o['durum']})" for o in t.get('sakatlik', []) if o['takim'] == kod]
            if eksik:
                print(f"  Eksik {(gosterim or {}).get(kod, kod)}: {', '.join(eksik)}")
        diger = ', '.join(f'{k} %{v * 100:.0f}' for k, v in t['tum_modeller'].items())
        print(f"  Modeller: {diger}")
        if t.get('data_quality',{}).get('issues'):
            print('  Data checks: '+ '; '.join(t['data_quality']['issues']))
        if t['az_veri']:
            print(f"  [!] Az geçmiş verisi olan takım: {', '.join(t['az_veri'])}; tahmin güvenilirliği düşük")


def oran_ayir(mac):
    """'Ev - Dep @1.30/2.14' → ('Ev - Dep', 1.30, 2.14). Oran yoksa None."""
    if '@' not in mac:
        return mac, None, None
    metin, oran = mac.rsplit('@', 1)
    parca = [o.strip().replace(',', '.') for o in oran.split('/')]
    if len(parca) != 2:
        raise ValueError('Oranlar @ev/deplasman biçiminde iki değer olmalı')
    sayi = lambda o: float(o) if o and o not in ('-', '?') else None
    values = [sayi(o) for o in parca]
    from .odds import decimal_probability
    for value in values:
        if value is not None:
            decimal_probability(value)
    return metin.strip(), *values


def run(lig, maclar, tarih, json_cikti=False, kaydet=False, injury_report=False, confidence_threshold=None, adaptive_form=False, hierarchical=False):
    if hierarchical and (lig!='ECW' or adaptive_form):raise ValueError('--hierarchical requires ECW and cannot combine with --adaptive-form')
    if adaptive_form and lig not in ('ECW','FEC','VTB'):
        raise ValueError('--adaptive-form requires an explicit ECW, FEC or VTB league')
    if confidence_threshold is not None and (not np.isfinite(confidence_threshold) or not .5<=confidence_threshold<=1):
        raise ValueError('Confidence threshold must be between 0.5 and 1')
    gecmis = pd.read_parquet('data/maclar.parquet')
    if Path('data/cba_games.parquet').exists():
        gecmis=pd.concat([gecmis,pd.read_parquet('data/cba_games.parquet')],ignore_index=True)
    for code in ('ECW','FEC','VTB','ABA','UKR','TR_BSL','ARG_LNB'):
        path=Path(f'data/competitions/{code}.parquet')
        if path.exists():gecmis=pd.concat([gecmis,pd.read_parquet(path)],ignore_index=True)
    for code in ASIA_CODES:
        path=Path(f'data/asia/{code}.parquet')
        if path.exists():gecmis=pd.concat([gecmis,pd.read_parquet(path)],ignore_index=True)
    tarih = tarih or pd.Timestamp.now(tz='Europe/Istanbul').isoformat()
    an = pd.Timestamp(tarih)
    an = (an.tz_localize('Europe/Istanbul') if an.tzinfo is None else an).tz_convert('UTC')
    gruplar, gosterim, atlanan, oranlar = {}, {}, [], {}
    for mac in maclar:
        try:
            mac, o1, o2 = oran_ayir(mac)
            parca = [s.strip() for s in mac.replace('–', '-').split(' - ')]
            if len(parca) != 2:
                raise ValueError('"Ev - Deplasman" biçiminde olmalı')
            if lig:
                kodlar = aktif_kodlar(gecmis, lig, an)
                bulunan = (lig, coz(lig, parca[0], kodlar), coz(lig, parca[1], kodlar))
            else:
                bulunan = lig_bul(parca[0], parca[1], gecmis, an)
        except ValueError as e:
            atlanan.append((mac, str(e)))
            continue
        gosterim[bulunan[1]], gosterim[bulunan[2]] = parca
        oranlar[bulunan[1:]] = (o1, o2)
        gruplar.setdefault(bulunan[0], []).append(bulunan[1:])
    rapor = None
    if 'NBA' in gruplar and injury_report:
        from .veri.sakatlik import son_rapor
        try:
            rapor = son_rapor(an)
        except Exception as e:  # rapor alınamazsa tahmin eksiksiz kadro varsayımıyla verilir
            import sys
            print(f'[!] Sakatlık raporu alınamadı: {e}',file=sys.stderr)
    sonuclar = [t for l, es in gruplar.items() for t in tahmin_et(l, es, tarih, rapor=rapor if l == 'NBA' else None, adaptive_form=adaptive_form,hierarchical=hierarchical)]
    for t in sonuclar:
        if confidence_threshold is not None:
            t['guven_esigi']=confidence_threshold
            t['threshold_passed']=max(t['ev_kazanir'],1-t['ev_kazanir'])>=confidence_threshold
            t['secildi']=t['threshold_passed'] and t.get('selection_eligible',True)
        o1, o2 = oranlar.get((t['ev'], t['dep']), (None, None))
        t['oran_ev'], t['oran_dep'] = o1, o2
        t['piyasa_ev'] = (1 / o1) / (1 / o1 + 1 / o2) if o1 and o2 else None
        if t['piyasa_ev'] is not None and t['lig'] == 'NBA':
            from .odds import market_blend
            t['birlesik_ev'] = market_blend(t['ev_kazanir'], t['piyasa_ev'])
        t['harman_ev'] = harman(t)
        if rapor is not None and t['lig'] == 'NBA':
            ilgili = rapor[rapor.takim.isin([t['ev'], t['dep']]) & rapor.durum.isin(['Out', 'Doubtful', 'Questionable'])]
            t['sakatlik'] = ilgili[['takim', 'oyuncu', 'durum']].to_dict('records')
            t['sakatlik_raporu'] = rapor.attrs.get('rapor')
    if kaydet and sonuclar:
        from .defter import kaydet as defter_kaydet
        import sys
        print(f'[defter] {defter_kaydet(sonuclar)} tahmin kaydedildi: defter/tahminler.csv',
              file=sys.stderr if json_cikti else sys.stdout)
    if json_cikti:
        print(json.dumps(dict(tahminler=sonuclar, atlanan=atlanan), ensure_ascii=False, indent=2))
    else:
        yazdir(sonuclar, gosterim)
        for mac, neden in atlanan:
            print(f"\n[atlandı] {mac}\n  {neden}")
    return sonuclar

