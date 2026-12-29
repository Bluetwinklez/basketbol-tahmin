from datetime import datetime

import pytest

from scripts.replay_arg_venue_pairs import compare, official_board, official_detail


def detail(ending=5):
    return f"""
    <div class="contenedor-info-partido-no-comenzado">
      <div class="info-fecha-campo"><span>18 diciembre 2026</span><span>21:30</span></div>
      <div id="status-partido">Finalizado</div>
      <div class="contenedor-equipo-no-comenzado"><div class="nombre">REGATAS (C)</div>
        <div id="score-local">98</div></div>
      <div class="contenedor-equipo-no-comenzado"><div class="nombre">INDEPENDIENTE (O)</div>
        <div id="score-visitante">94</div></div>
    </div>
    <li class="accion FINAL-PARTIDO"><strong class="titulo"><span>{ending}</span></strong></li>
    """ + "".join(f'<li class="accion FINAL-PERIODO"><strong class="titulo"><span>{i}</span></strong></li>'
                  for i in range(1, 6))


def board():
    return official_board("""
      <table><tr class="fila-tabla-calendarios">
        <td class="celda-nombre">REGATAS (C)</td><td class="resultados">98</td>
        <td class="resultados">94</td><td class="celda-nombre">INDEPENDIENTE (O)</td>
        <td class="fecha-campo"><strong>18/12/2026 21:30</strong></td>
        <td><a href="/laliga/partido/rotated/regatas-c-vs-independiente-o">match</a></td>
      </tr></table>
    """)


@pytest.fixture
def row():
    return dict(event_id="one", home="ARG_LNB_REGATAS", away="ARG_LNB_INDEPENDIENTE",
                fixture_source="https://www.laliganacional.com.ar/laliga/partido/old/regatas-c-vs-independiente-o",
                scheduled_tip_utc="2026-12-19T00:30Z", reference_frozen_at="2026-12-16T00:00Z",
                reference_sha256="one", reference_home=.57, candidate_home=.55)


def test_rotated_token_and_overtime(row):
    result = compare(row, official_detail(detail()), board(), "2026-12-19T04:00Z")
    assert result["scores"] == (98, 94) and result["periods"] == 5
    assert result["reference"]["correct"] == result["candidate"]["correct"] == 1
    assert not result["already_in_main_ledger"]


@pytest.mark.parametrize("value", [detail(4), detail().replace("Finalizado", "En juego")])
def test_reject_nonterminal_or_period_disagreement(value):
    with pytest.raises(ValueError):
        official_detail(value)


@pytest.mark.parametrize("case", ["team", "clock", "score", "duplicate", "ledger"])
def test_reject_wrong_identity_or_final(row, case):
    listing, ledger = board(), None
    teams, points, local, slug = listing[0]
    if case == "team":
        row["home"], row["away"] = row["away"], row["home"]
    elif case == "clock":
        listing = [(teams, points, datetime.fromisoformat("2026-12-19T02:00Z"), slug)]
    elif case == "score":
        listing = [(teams, (97, 94), local, slug)]
    elif case == "duplicate":
        listing *= 2
    else:
        ledger = dict(reference_sha256="different")
    with pytest.raises(ValueError):
        compare(row, official_detail(detail()), listing, "2026-12-19T04:00Z", ledger)
