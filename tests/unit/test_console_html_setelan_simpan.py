"""One save bar for the whole of Setelan, shown only when something changed (rule 42, 2026-12-11).

Every field remembers the value it was loaded with (`dataset.awal`, written by `catatAwal`);
`kotorSetelan` lists the fields that differ, `bagianBerubah` turns them into the parts the one
Simpan sends, and Batal puts them back. Browser: `tests/browser/test_browser_setelan.py`.
"""
from __future__ import annotations

import json

import pytest
from konsol_js import HTML, NODE, fungsi, jalankan

butuh_node = pytest.mark.skipif(NODE is None, reason="node tidak ada")

# The kind of control behind each id; anything not named is a text field.
JENIS = {
    "set-sumbu": "pilih", "set-nfc-pembaca": "pilih", "set-alur": "pilih",
    "set-otomatis-lines": "lines",
    **{i: "switch" for i in ("set-dev", "set-dummy", "set-tampil-garis", "set-tampil-roi", "set-ftp-aktif",
                             "set-otomatis", "set-scanner", "set-slip")},
}
# What the server answered on load, per id (default: text "", switch false, pilih "a").
AWAL = {"set-conf": "0.5", "set-sumbu": "tegak", "set-cutoff": "00:00", "set-alur": "autoerp"}

FUNGSI = ["kolomSetelan", "nilaiKolom", "catatAwal", "kotorSetelan", "bagianBerubah", "batalSetelan"]


def _bagian_setelan() -> str:
    awal = HTML.index("const BAGIAN_SETELAN = {")
    return HTML[awal : HTML.index("\n};", awal) + 3]


def _dom(tanpa_tanda: bool = True) -> str:
    """A fake field per id of BAGIAN_SETELAN, loaded (`catatAwal`) with the values in AWAL."""
    return f"""
{_bagian_setelan()}
const JENIS = {json.dumps(JENIS)};
const AWAL = {json.dumps(AWAL)};
const el = {{ "set-pesan": {{ textContent: "x" }} }};
const $ = (id) => el[id];
function bikin(id, jenis, nilai) {{
  const e = {{ id, tagName: jenis === "pilih" || jenis === "lines" ? "DIV" : "INPUT", dataset: {{}}, attrs: {{}},
    disabled: true, type: jenis === "switch" ? "checkbox" : "text", kejadian: [],
    classList: {{ contains: (c) => (c === "pilih" && jenis === "pilih") || (c === "setelan-lines" && jenis === "lines") }},
    getAttribute(n) {{ return this.attrs[n] ?? null; }}, setAttribute(n, v) {{ this.attrs[n] = String(v); }},
    removeAttribute(n) {{ delete this.attrs[n]; }}, contains(o) {{ return o === this; }}, closest: () => null,
    dispatchEvent(ev) {{ this.kejadian.push(ev.type + (ev.bubbles ? "" : ":tanpa-gelembung")); }} }};
  if (jenis === "pilih") e.dataset.nilai = nilai ?? "a";
  else if (jenis === "switch") e.checked = nilai ?? false;
  else if (jenis === "lines") {{
    e.chips = ["line-1", "line-2"].map((line, i) => ({{ dataset: {{ line }}, attrs: {{ "aria-pressed": String(i === 0) }},
      getAttribute(n) {{ return this.attrs[n]; }}, setAttribute(n, v) {{ this.attrs[n] = String(v); }} }}));
    e.querySelectorAll = (s) => (s.includes('aria-pressed="true"')
      ? e.chips.filter((c) => c.attrs["aria-pressed"] === "true") : e.chips);
  }} else e.value = nilai ?? "";
  el[id] = e;
}}
for (const id of Object.values(BAGIAN_SETELAN).flat()) bikin(id, JENIS[id] || "text", AWAL[id]);
const aturPilih = (root, v) => {{ root.dataset.nilai = v; return true; }};
{"const tandaiKotor = () => {};" if tanpa_tanda else ""}
const muat = () => {{ for (const e of kolomSetelan()) catatAwal(e); }};
const kotor = () => kotorSetelan().map((e) => e.id);
"""


def _jalan(ekspresi: str, fungsi_dipakai: list[str] | None = None, tanpa_tanda: bool = True):
    return jalankan(fungsi_dipakai or FUNGSI, f"(() => {{ {ekspresi} }})()", tambahan=_dom(tanpa_tanda))


@butuh_node
def test_kotor_empty_after_load():
    assert _jalan("muat(); return [kotor(), $('set-conf').dataset.awal, $('set-conf').disabled];") == [
        [], "0.5", False]


@butuh_node
def test_kotor_lists_changed_field():
    hasil = _jalan("""muat();
      $('set-conf').value = '0.7';
      $('set-otomatis-lines').chips[1].setAttribute('aria-pressed', 'true');
      $('set-ftp-sandi').value = 'rahasia';
      return kotor();""")
    assert sorted(hasil) == ["set-conf", "set-ftp-sandi", "set-otomatis-lines"]


@butuh_node
def test_kotor_ignores_edit_back_to_saved():
    assert _jalan("""muat();
      $('set-conf').value = '0.7'; $('set-conf').value = '0.5';
      $('set-ftp-sandi').value = 'x'; $('set-ftp-sandi').value = '';
      $('set-sumbu').dataset.nilai = 'mendatar'; $('set-sumbu').dataset.nilai = 'tegak';
      return kotor();""") == []


@butuh_node
def test_a_field_whose_load_failed_is_never_dirty():
    """No snapshot = never sent: its empty form would overwrite the server (cutoff since batch 5.11)."""
    assert _jalan("$('set-cutoff').value = '13:00'; return kotor();") == []


@butuh_node
@pytest.mark.parametrize(("ubah", "jumlah", "tersembunyi"), [("", "0", True), ("$('set-conf').value = '0.9';", "1", False)])
def test_bar_hidden_when_clean(ubah, jumlah, tersembunyi):
    stub = """
    el["set-simpan-bar"] = { hidden: false, offsetHeight: 72 };
    el["set-ubah-jumlah"] = { textContent: "" };
    const dipasang = {};
    var document = { querySelectorAll: () => [], querySelector: () => null,
                     documentElement: { style: { setProperty: (k, v) => { dipasang[k] = v; } } } };
    let subSetelan = "deteksi";
    const bagianAktif = () => "ambang";
    """
    hasil = jalankan(
        [*FUNGSI, "tandaiKotor", "tombolBagian"],
        f"(() => {{ muat(); {ubah} tandaiKotor(); return [$('set-simpan-bar').hidden, $('set-ubah-jumlah').textContent, dipasang]; }})()",
        tambahan=_dom(tanpa_tanda=False) + stub,
    )
    assert hasil[0] is tersembunyi
    assert hasil[1] == f"{jumlah} setelan diubah"
    assert hasil[2] == ({} if tersembunyi else {"--tinggi-bilah-simpan": "72px"})


@butuh_node
def test_batal_restores_switch_and_pilih():
    hasil = _jalan("""muat();
      $('set-dev').checked = true;
      $('set-sumbu').dataset.nilai = 'mendatar';
      $('set-conf').value = '0.9'; $('set-conf').setAttribute('aria-invalid', 'true');
      $('set-otomatis-lines').chips[0].setAttribute('aria-pressed', 'false');
      batalSetelan();
      return [kotor(), $('set-dev').checked, $('set-sumbu').dataset.nilai, $('set-conf').value,
              $('set-conf').getAttribute('aria-invalid'), $('set-pesan').textContent,
              $('set-dev').kejadian, $('set-sumbu').kejadian, $('set-conf').kejadian];""")
    # Each restore fires the event an edit fires, bubbling, so the label of the line axis, the
    # number preview and the token chips follow.
    assert hasil == [[], False, "tegak", "0.5", None, "", ["change"], ["pilih"], ["input"]]


@butuh_node
def test_an_edit_typed_while_its_post_is_on_the_way_stays_dirty():
    """The snapshot is what was SENT (`potretBagian` taken with the body), not what the field
    holds when the answer comes back."""
    hasil = jalankan(
        [*FUNGSI, "catatBagian", "potretBagian"],
        """(() => { muat();
          $('set-conf').value = '0.7';
          const potret = potretBagian('utama');
          $('set-conf').value = '0.8';
          catatBagian('utama', potret);
          return [kotor(), $('set-conf').dataset.awal]; })()""",
        tambahan=_dom(),
    )
    assert hasil == [["set-conf"], "0.7"]


@butuh_node
def test_bagian_berubah_has_no_forced_utama():
    hasil = _jalan("muat(); return bagianBerubah();")
    assert hasil == {b: False for b in ("utama", "dummy", "nfc", "alur", "penugasan", "scanner", "slip", "cutoff")}


@butuh_node
@pytest.mark.parametrize(("ubah", "bagian"), [
    ("$('set-otomatis').checked = true;", "penugasan"),
    ("$('set-otomatis-lines').chips[1].setAttribute('aria-pressed', 'true');", "penugasan"),
    ("$('set-scanner').checked = true;", "scanner"),
    ("$('set-slip').checked = true;", "slip"),
    ("$('set-cutoff').value = '06:00';", "cutoff"),
    ("$('set-conf').value = '0.6';", "utama"),
    ("$('set-dummy').checked = true;", "dummy"),
    ("$('set-nfc-format').value = '{ALAT}{YY}{NNN}';", "nfc"),
    ("$('set-alur').dataset.nilai = 'nfc';", "alur"),
])
def test_bagian_berubah_covers_penugasan_scanner_slip_cutoff(ubah, bagian):
    hasil = _jalan(f"muat(); {ubah} return bagianBerubah();")
    assert [b for b, v in hasil.items() if v] == [bagian]


def test_bar_markup_and_the_old_buttons_are_gone():
    bilah = HTML.split('id="set-simpan-bar"', 1)[1].split("</div>", 1)[0]
    assert 'id="set-ubah-jumlah"' in bilah
    assert '<button type="button" id="set-batal" class="bahaya" data-ikon="batal"' in bilah
    assert bilah.index('id="set-batal"') < bilah.index('id="set-simpan" class="utama"')
    for lama in ("set-penugasan-simpan", "set-scanner-simpan", "set-slip-simpan", "set-cutoff-simpan"):
        assert lama not in HTML


def test_every_part_goes_inside_the_one_lock():
    simpan = HTML.split('$("set-simpan").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    kunci = simpan.index("await denganSibuk(tombol")
    for jalur in ("/api/console/dev/auto-assign", "/api/console/dev/scanner-qr", "/api/console/dev/slip",
                  "/api/console/dev/shift", "/api/console/dev/timbangan-dummy", "/api/console/dev/truck-flow"):
        assert simpan.index(jalur) > kunci, jalur
    # Both questions come before the lock, so the focus can come back to the button (F12).
    assert simpan.index("cutoffPerluTanya(") < kunci and simpan.index("konfirmasiAlurNfcJudul") < kunci


def test_kirim_ulang_posts_the_line_settings_inside_the_lock():
    blok = HTML.split('$("set-kirim-ulang").addEventListener("click"', 1)[1].split("\n}));", 1)[0]
    assert "denganSibuk(" in blok and 'setelanUtamaTerkirim(await api("/api/console/dev/setelan"' in blok
    assert "body: JSON.stringify(isianSetelan())" in blok
    # Never the unsaved edit, never an empty form whose load failed.
    assert "bagianBerubah().utama" in blok and '$("set-conf").dataset.awal === undefined' in blok
    assert 'catatBagian("utama", potret);' in fungsi("setelanUtamaTerkirim") and "potretBagian(\"utama\")" in blok


def test_open_setelan_keeps_unsaved_edits():
    """Review Focus 2: opening the tab again (or the language switch) never reloads over edits."""
    muat = fungsi("muatSetelan")
    assert "if (kotorSetelan().length) return;" in muat
    assert muat.index("if (kotorSetelan().length) return;") < muat.index('api("/api/console/dev/setelan")')


def test_roi_reset_tells_the_save_bar():
    """Task 5 review: Back to default empties the four inputs from code, which fires no event."""
    blok = HTML.split('$("set-roi-reset").addEventListener("click"', 1)[1].split("\n});", 1)[0]
    assert 'el.value = "";' in blok and "tandaiKotor();" in blok


def test_save_bar_count_has_a_singular_form_in_english():
    assert 'setelanDiubahSatu:"{n} setting changed"' in HTML
    assert 'setelanDiubahSatu:"{n} setelan diubah"' in HTML
    assert 'kotor.length === 1 ? "setelanDiubahSatu" : "setelanDiubahJumlah"' in HTML
