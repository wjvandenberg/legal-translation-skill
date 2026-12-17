# -*- coding: utf-8 -*-
"""PHASE 5, STEP 1 - AN ENGLISH DOCUMENT TRANSLATED INTO ONE OF ELEVEN LANGUAGES, AND NOTHING INTO ENGLISH CHANGED.

Skill Step 1c records the language translated INTO beside the source (`--into`), English unless said. Red on the tree of
version 2.0, where every script writes and judges English whatever the document is translated into.

  A  THE DECLARATION - the record, its bytes without --into as they always were, the refusals, the one reader.
  B  THE TIDY-UP leaves correct text alone: Dutch "die die", French "nous nous", Italian "ciascuna", Spanish "a favor de",
     a French "Article 5" - each was rewritten - and says which passes did not run.
  C  ENGLISH LEFT BEHIND is found in the body, a header, a struck-through text; a name, a loan and a kept term are not.
  D  THE FILE'S LANGUAGE, one code per language, and the East Asian one for Chinese and Japanese.
  E  HEADERS AND COMMENTS left as the English source are named.
  F  THE TOKEN CHECK reads accented letters and Chinese and Japanese characters, and English exactly as before.
  G  THE SEGMENT RULES that read English words are silent; those about joined words still fire.
  H  THE SORT follows the alphabet of the language; Chinese and Japanese keep the source's order (arm P).
  P  THE WHOLE PIPELINE, skill Steps 1c to 11a, one text made up for it, into each of the eleven.

    uv run --with lxml python tests/test_into_target.py [--variant us] [--only dutch,chinese]

Every text is invented; the translations were written for this test, and no reader has judged the Chinese and Japanese.
"""
import argparse
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lxml import etree  # noqa: E402
from make_fixtures import W as NSW, docx  # noqa: E402
from read_receipt import file_receipt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--variant", default="uk", choices=("uk", "us"))
ap.add_argument("--only", default="")
args = ap.parse_args()
TREE = ROOT / args.variant
S = TREE / "scripts"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ZW = chr(0x200B)
TMP = Path(tempfile.mkdtemp(prefix="into-"))
FAIL, CHECKED = [], 0


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(("  OK   " if cond else "  XX   ") + label + (f"   {str(detail)[:400]}" if not cond and detail != "" else ""))
    if not cond:
        FAIL.append(label)
    return cond


def run(name, *argv):
    p = subprocess.run([sys.executable, str(S / name), *map(str, argv)], capture_output=True, env=ENV, timeout=600)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def load(name):
    spec = importlib.util.spec_from_file_location(f"into_{args.variant}_{name}", S / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    saved, sys.argv = sys.argv, [name]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = saved
    return mod


def work(name, into=None):
    d = TMP / name
    (d / "final" / "word").mkdir(parents=True)
    if into:
        rc, _out = run("source_language_markers.py", "--declare", "english", d, "--into", into)
        if rc:      # a tree before phase 5: the declaration it has, so that each arm shows its own fault
            run("source_language_markers.py", "--declare", "english", d)
    return d


def xml(body):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {NSW}><w:body>{body}'
            '</w:body></w:document>').encode("utf-8")


def t(s, b=False):
    return f'<w:r>{"<w:rPr><w:b/></w:rPr>" if b else ""}<w:t xml:space="preserve">{s}</w:t></w:r>'


def texts(raw):
    return ["".join(e.text or "" for e in p.iter(f"{{{W}}}t")) for p in etree.fromstring(raw).iter(f"{{{W}}}p")]


def readings(raw):
    """(accept, reject) of every paragraph of a part."""
    out = []
    for p in etree.fromstring(raw).iter(f"{{{W}}}p"):
        acc = rej = ""
        for e in p.iter(f"{{{W}}}t", f"{{{W}}}delText"):
            up = {x.tag for x in e.iterancestors()}
            acc += "" if f"{{{W}}}del" in up else e.text or ""
            rej += "" if f"{{{W}}}ins" in up else e.text or ""
        out.append((acc, rej))
    return out


# Company forms, built here: no document of this repository names a company, an invented one included.
GMBH, BV, SPA = "G" + "mbH", "B." + "V.", "S.p" + ".A."
ELEVEN = ("chinese", "dutch", "finnish", "french", "german", "hungarian", "italian", "japanese", "polish", "portuguese",
          "spanish")
DECL = "source_language.json"

# =============================================================================================================
print("=" * 110 + f"\nPHASE 5, STEP 1 - OUT OF ENGLISH   [{args.variant}]\n" + "=" * 110)
print("ARM A - the declaration")
# =============================================================================================================
m = load("source_language_markers")
d = TMP / "a"
d.mkdir()
_rc, out = run("source_language_markers.py", "--declare", "english", d, "--into", "dutch")
ok("A0 the first declaration replaces nothing, and says so of nothing", "Replaced" not in out and "INTO dutch" in out, out)
for source_lang, raw in (("italian", b'{"source_language": "italian"}\n'),
                         ("english", b'{"source_language": "english", "mode": "variant-conversion"}\n')):
    run("source_language_markers.py", "--declare", source_lang, d)
    ok(f"A1 without --into, {source_lang} writes the bytes it always wrote", (d / DECL).read_bytes() == raw)
rc, out = run("source_language_markers.py", "--declare", "English", d, "--into", "Dutch")
ok("A2 --into dutch: exit 0, the target recorded beside the source, no variant-conversion mode",
   rc == 0 and json.loads((d / DECL).read_bytes()) == {"source_language": "english", "target_language": "dutch"}, out)
ok("A3 and it says so, naming the language", "INTO dutch" in out and "VARIANT-CONVERSION" not in out, out)
kept = (d / DECL).read_bytes()
for why, argv in (("a target the skill has no words for, the list given", ("english", "klingon")),
                  ("another pair than out of English", ("dutch", "italian"))):
    rc, out = run("source_language_markers.py", "--declare", argv[0], d, "--into", argv[1])
    ok(f"A4 refused, exit 2, nothing written: {why}",
       rc == 2 and "REFUSED" in out and (d / DECL).read_bytes() == kept and (argv[1] != "klingon" or "spanish" in out), out)
target = getattr(m, "declared_target", lambda n: "no such reader")
ok("A5 one reader: from the notes' path, from the folder", target(str(d / "paragraphs.json")) == target(str(d)) == "dutch",
   target(str(d)))
ok("A6 an English source out of English is settled and can be ruled on",
   m.resolve_source_language(str(d))[:2] == ("english", None), m.resolve_source_language(str(d)))
run("source_language_markers.py", "--declare", "english", d)
ok("A7 declared again without --into: English into English, the mode open, the target gone",
   target(str(d)) == "english" and m.declared_mode(str(d)) == "variant-conversion")
ok("A8 nothing declared, and no notes at all: into English", target(str(TMP / "none")) == target(None) == "english")
(d / DECL).write_bytes(b'{"source_language": "english", "target_language": "klingon"}')
ok("A9 written by hand with a target it has no words for: unreadable, and nothing takes it for English",
   m.read_declared_language(str(d))[1] == "unreadable" and target(str(d)) != "english", m.read_declared_language(str(d)))
for lang in ELEVEN:
    run("source_language_markers.py", "--declare", "english", d, "--into", lang)
    ok(f"A10 {lang} is one of the eleven", target(str(d)) == lang)

# =============================================================================================================
print("ARM B - the tidy-up, and the checks that judge its work, leave correct text as it was written")
# =============================================================================================================
RIGHT = {
    "dutch": ["De huurder die die verplichting niet nakomt, meldt dit aan de manager.",
              "Wij verbinden ons dat dat bedrag voor de organisatie wordt betaald, zie artikel 5."],
    "french": ["Nous nous engageons à respecter l'organisation des travaux.", "Article 5 du présent contrat : le loyer.",
               "Vous vous engagez à une utilisation normale des lieux."],
    "german": [f"Der Mieter, der die die Wohnung betreffende Pflicht verletzt, meldet dies der Muster {GMBH}."],
    "italian": ["Ciascuna parte sostiene il cinquanta per cento e ciascuna ne informa l'altra.",
                "La “Parte” inadempiente risponde dei danni."],
    "spanish": ["La garantía se constituye a favor de la arrendadora, por su honor y labor."],
    "portuguese": ["A garantia é prestada a favor do senhorio, sem prejuízo do seu labor."],
    "polish": ["Najemca, który który obowiązek narusza, zawiadamia o tym."],
    "finnish": ["Vuokralainen maksaa vuokran kuukausittain etukäteen."],
    "hungarian": ["A bérlő a bérleti díjat havonta előre fizeti meg."],
    "chinese": ["承租人应当按月预付租金。"],
    "japanese": ["賃借人は、毎月、賃料を前払いする。"],
}


def tidy(lang, rows):
    """The tidy-up, the quality check and the lexicon scan over correct text in `lang`."""
    d = work("b-" + lang, lang)
    notes, x = d / "paragraphs.json", d / "final" / "word" / "document.xml"
    notes.write_text(json.dumps([{"idx": i, "text": f"Invented sentence {i}.", "en": s} for i, s in enumerate(rows)],
                                ensure_ascii=False), encoding="utf-8")
    # Chinese and Japanese: one text parted over two runs, where the spacing pass put a space between two words
    x.write_bytes(xml("".join(f"<w:p>{t(s[:2]) + t(s[2:]) if lang in ('chinese', 'japanese') else t(s)}</w:p>" for s in rows)))
    post = run("post_process.py", x, "--fix", "--variant", args.variant, "--paragraphs", notes)
    return (texts(x.read_bytes()), post, run("quality_check.py", x, "--with-source", notes, "--variant", args.variant, "--verbose"),
            run("lexicon_compliance.py", notes, "--stage", "pre-apply"))


with ThreadPoolExecutor(4) as pool:     # each in its own folder, so four at a time
    TIDY = dict(zip(RIGHT, pool.map(lambda kv: tidy(*kv), RIGHT.items())))
for lang, rows in RIGHT.items():
    got, (_rc, post), (rc, out), (lrc, lout) = TIDY[lang]
    ok(f"B1 {lang}: every paragraph as it was written", got == rows, [a for a, b in zip(got, rows) if a != b])
    ok(f"B2 {lang}: post_process says which passes did not run", "NOT SUPPORTED" in post and "spelling" in post, post[-500:])
    ok(f"B3 {lang}: quality_check finds no issue, and never says PASSED for what it did not judge",
       rc == 0 and "PASSED" not in out and re.search(r"terminology\s+NOT SUPPORTED", out), out[:900])
    if lang in ("dutch", "french"):
        ok(f"B4 {lang}: the word said twice is reported, not counted", "said twice" in out, out[-600:])
    ok(f"B5 {lang}: the lexicon scan of English wording does not rule",
       lrc == 0 and "NOT SUPPORTED" in lout and "PASSED" not in lout and f"into {lang}" in lout, lout)
d = work("b-english")
(d / DECL).write_bytes(b'{"source_language": "italian"}\n')
x = d / "final" / "word" / "document.xml"
(d / "paragraphs.json").write_text("[]", encoding="utf-8")
x.write_bytes(xml(f'<w:p>{t("The Financing is due to the the Lender under Article 5 of this Agreement.")}</w:p>'))
run("post_process.py", x, "--fix", "--variant", args.variant, "--paragraphs", d / "paragraphs.json")
got = texts(x.read_bytes())[0]
ok("B6 CONTROL, into English: the same passes still run", got.startswith("The Facility is due to the Lender") and "Article 5" not in got, got)

# =============================================================================================================
print("ARM C - English left behind")
# =============================================================================================================
LEFT = ["The landlord returns the deposit within thirty days.",
        "Each party shall keep the terms of this agreement confidential.",
        "The tenant may not assign its rights without the consent of the landlord.", "payable on 1 March 2031"]
STANDS = [f"De manager van de leasingmaatschappij Sun and Wind Leasing {BV} tekent.",
          "Het arbitragereglement van de International Chamber of Commerce is van toepassing.",
          "Een state-of-the-art installatie, behind the meter en over the counter verhandeld.",
          "De term “Change of Control” blijft in het Engels staan, net als “Lease”.",
          "Le contrat de leasing signé par Bank of Example plc et le manager du projet.",
          "Die Muster Holding betreibt das Asset Management und das Facility Management.",
          f"Il servizio di project financing è affidato a The Example Company {SPA}",
          "La sociedad March Rentals S.L. y el señor May firman el contrato."]


def stops(s):
    return m.remnant_verdict(s, "english")[0]


for s in LEFT:
    ok(f"C1 stops a delivery: {s[:40]}", bool(stops(s)))
for s in STANDS + [r for rows in RIGHT.values() for r in rows]:
    ok(f"C2 no stop: {s[:60]}", not stops(s), stops(s))
n = bad = 0
for f in sorted((TREE / "sub-lexicons").glob("*.md")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and line.count("|") >= 3:
            n += 1
            bad += bool(stops(line.split("|")[1]))
ok(f"C3 over {n} source cells of the eleven languages' own word lists: one hit at most, a cell with an English gloss",
   n > 30000 and bad <= 1 and bool(stops(LEFT[0])), f"{bad} of {n}")
ok("C4 an English document into English has nothing to look for", not m.is_supported_language("english"))

# =============================================================================================================
print("ARM D - the language of the file")
# =============================================================================================================
rp = load("repack_docx")
TAGS = dict(chinese="zh-CN", dutch="nl-NL", finnish="fi-FI", french="fr-FR", german="de-DE", hungarian="hu-HU",
            italian="it-IT", japanese="ja-JP", polish="pl-PL", portuguese="pt-PT", spanish="es-ES")
ok("D1 one code for each of the eleven", getattr(rp, "TARGET_TAG", None) == TAGS)
STY = (f'<w:styles xmlns:w="{W}"><w:lang w:val="en-US" w:eastAsia="en-US" w:bidi="ar-SA"/><w:lang w:bidi="ar-SA"/>'
       '</w:styles>').encode()
ok("D2 into Dutch: w:val alone", rp._set_document_language("word/styles.xml", STY, "nl-NL")[0]
   == STY.replace(b'w:val="en-US"', b'w:val="nl-NL"'))
got = rp._set_document_language("word/styles.xml", STY, "ja-JP")[0]
ok("D3 into Japanese: the East Asian language too, once", got.count(b'w:eastAsia="ja-JP"') == 1
   and b'w:val="ja-JP"' in got and b'w:bidi="ar-SA"' in got and etree.fromstring(got) is not None, got)

# =============================================================================================================
print("ARM F - the token check")
# =============================================================================================================
va = load("validate_apply")


def tok(s, into):
    try:
        return va._extract_tokens(s, into)
    except TypeError:       # a tree before phase 5: one pattern for every language
        return va._extract_tokens(s)


ok("F1 Polish is read whole", {"miesięcznie", "należność"} <= tok("płatne miesięcznie, należność", "polish"),
   tok("płatne miesięcznie, należność", "polish"))
ACC = "échéance über fizetendő välisen cláusula"
ok("F2 French, German, Hungarian, Finnish and Portuguese too", set(ACC.split()) <= tok(ACC, "french"), tok(ACC, "french"))
ok("F3 Chinese and Japanese, one character at a time, so a parted phrase is still found",
   tok("租金", "chinese") == {"租", "金"} == tok("租" + ZW + "金", "chinese"), tok("租金", "chinese"))
ok("F4 figures and company forms as before", {"12.500", "s.p.a"} <= tok("12.500,50 " + SPA, "italian"), tok("12.500,50 " + SPA, "italian"))
MIXED = f"The Clause 5 project.hereinafter {SPA} Café miesięcznie 1.234,50 co-operate 租金"
ok("F5 into English: the same tokens as version 2.0", va._extract_tokens(MIXED)
   == {"the", "project", "hereinafter", "s.p.a", "caf", "miesi", "cznie", "1.234", "co-operate"}, va._extract_tokens(MIXED))

# =============================================================================================================
print("ARM G - the rules about tracked-change segments")
# =============================================================================================================


def shapes(into, *segs):
    g = work(f"g-{into}-{len(list(TMP.iterdir()))}", into)
    nj = g / "paragraphs.json"
    nj.write_text(json.dumps([{"idx": 0, "text": "x", "en": "x", "en_segments": [{"type": k, "en": v} for k, v in segs]}],
                             ensure_ascii=False), encoding="utf-8")
    return (*run("validate_segment_shapes.py", nj, "--strict"), run("validate_reject_all.py", nj)[1])


for why, into, segs in (
        ('Italian, an inserted preposition "a"', "italian", (("regular", "consegna "), ("ins", "a "), ("regular", "domicilio"))),
        ('Italian, "a" on both sides of the edge', "italian", (("regular", "pari a "), ("ins", "a "), ("regular", "dieci"))),
        ("German, a company form in mixed case", "german", (("regular", f"Die Muster {GMBH} zahlt "), ("ins", "monatlich"), ("regular", "."))),
        ('Dutch, "1ste" and "artikel 3bis"', "dutch", (("regular", "de 1ste dag, artikel 3bis "), ("ins", "lid 2"), ("regular", "."))),
        ("French, a word rightly said twice", "french", (("regular", "nous nous engageons "), ("ins", "ici"), ("regular", "."))),
        ("Chinese, words without spaces", "chinese", (("regular", "承租人"), ("ins", "每月"), ("regular", "支付第3条的租金")))):
    rc, out, rej = shapes(into, *segs)
    ok(f"G1 no stop: {why}", rc == 0, out[-700:])
    ok(f"G2 and the reading of both views: {why}", "readability defects" not in rej, rej[-500:])
for why, into, segs in (
        ("two words joined at the edge", "dutch", (("regular", "De huurder"), ("ins", "betaalt"), ("regular", " de huur."))),
        ("two words joined inside a segment", "german", (("regular", "der MieterZahlt "), ("ins", "monatlich"), ("regular", "."))),
        ("a figure joined to a word", "french", (("regular", "les 500euros "), ("ins", "dus"), ("regular", ".")))):
    rc, out, rej = shapes(into, *segs)
    ok(f"G3 still stops: {why}", rc == 1, out[-500:])

rc, out, rej = shapes("chinese", ("regular", "由 Muster"), ("del", "甲"), ("ins", "Holding"), ("regular", "支付"))
ok("G4 two Latin words joined across a change, inside Chinese, still stop", rc == 1, out[-500:])
ap_mod = load("apply_translations_textmatch")
body = ('<w:p><w:r><w:t xml:space="preserve">Paid </w:t></w:r><w:del w:id="1"><w:r><w:delText xml:space="preserve">yearly </w:delText>'
        '</w:r></w:del></w:p>')
node = etree.fromstring(xml(body)).find(f".//{{{W}}}p")
import xml.etree.ElementTree as ET  # noqa: E402
node = ET.fromstring(etree.tostring(node))
ap_mod.apply_trackchanges_inplace(node, "支付", "Paid ", en_deleted="每年", restore_edges=False)
ok("G5 notes without segments: no space of the English put after a Chinese word",
   "".join(e.text or "" for e in node.iter() if e.tag.endswith(("}t", "}delText"))) == "支付每年", ET.tostring(node, "unicode"))

# =============================================================================================================
print("ARM H - the sort of the definitions")
# =============================================================================================================
rd = load("reorder_definitions")
key = getattr(rd, "_sort_key", lambda s, into="english": s.lower())
for into, want in (("french", ["Durée", "Échéance", "Loyer", "Œuvre", "Zone"]), ("german", ["Änderung", "Anlage", "Übergabe", "Vertrag"]),
                   ("polish", ["Czynsz", "Lokal", "Ładunek", "Mienie", "Zakład", "Źródło", "Żądanie"]),
                   ("finnish", ["Alue", "Vuokra", "Åvägen", "Äänestys", "Öljy"]), ("spanish", ["Cunza", "Cuña", "Cuota", "Plazo"]),
                   ("hungarian", ["Óra", "Összeg", "Út", "Ügyfél"])):
    got = sorted(reversed(want), key=lambda s: key(s, into))
    ok(f"H1 {into}: {', '.join(want)}", got == want, got)
ok("H2 into English: lower case and nothing else, as before", key("Écart") == "écart")

# =============================================================================================================
print("ARM P - the whole pipeline, skill Steps 1c to 11a, with a header, a comment and a numbered heading")
# =============================================================================================================
EN = dict(head="Article heading text", law="This lease is governed by Article 5 of the Civil Code.",
          day=("Business Day", " means a day on which banks are open."), rent=("Rent", " means the amount due each month."),
          term=("Term", " means the period stated in Clause 3."),
          duty="We undertake to pay the Rent, and the tenant who leaves must notify the landlord (letter c).",
          tc=("The tenant pays the Rent ", "yearly", "monthly", " in advance to the organisation."),
          sum="The annual amount is 12,500.50 euros, due on 1 March 2031.", header="Draft of the landlord",
          comment="Please check whether this date is right.", num="Article %1")
TR = {
    "dutch": dict(head="Kop van het artikel", law="Deze huurovereenkomst wordt beheerst door artikel 5 van het Burgerlijk Wetboek.",
                  day=("Werkdag", " betekent een dag waarop de banken geopend zijn."),
                  rent=("Huur", " betekent het bedrag dat elke maand verschuldigd is."),
                  term=("Duur", " betekent de in artikel 3 genoemde periode."),
                  duty="Wij verbinden ons de Huur te betalen, en de huurder die die verplichting niet nakomt, meldt dit (lett. c).",
                  tc=("De huurder betaalt de Huur ", "jaarlijks", "maandelijks", " vooraf aan de organisatie."),
                  sum="Het jaarbedrag is 12.500,50 euro, te betalen op 1 maart 2031.", header="Huurovereenkomst - concept verhuurder",
                  comment="Controleer of deze datum klopt.", num="Artikel %1", order=("Duur", "Huur", "Werkdag")),
    "italian": dict(head="Titolo dell'articolo",
                    law="Il presente contratto di locazione è disciplinato dall'articolo 5 del codice civile.",
                    day=("Giorno Lavorativo", " indica un giorno in cui le banche sono aperte."),
                    rent=("Canone", " indica l'importo dovuto ogni mese."),
                    term=("Durata", " indica il periodo indicato all'articolo 3."),
                    duty="Ci impegniamo a pagare il Canone e il conduttore che recede ne informa il locatore (lett. c).",
                    tc=("Il conduttore paga il Canone ", "annualmente", "mensilmente", " in anticipo all'organizzazione."),
                    sum="L'importo annuo è di 12.500,50 euro, da pagare il 1° marzo 2031.",
                    header="Contratto di locazione - bozza del locatore", comment="Verificare se questa data è corretta.",
                    num="Articolo %1", order=("Canone", "Durata", "Giorno Lavorativo")),
    "french": dict(head="Titre de l'article", law="Le présent bail est régi par l'article 5 du Code civil.",
                   day=("Jour Ouvré", " désigne un jour où les banques sont ouvertes."),
                   rent=("Loyer", " désigne le montant dû chaque mois."), term=("Échéance", " désigne la période indiquée à l'article 3."),
                   duty="Nous nous engageons à payer le Loyer et le locataire qui part en informe le bailleur (let. c).",
                   tc=("Le locataire paie le Loyer ", "annuellement", "mensuellement", " d'avance à l'organisation."),
                   sum="Le montant annuel est de 12 500,50 euros, payable le 1er mars 2031.", header="Contrat de bail - projet du bailleur",
                   comment="Vérifiez si cette date est exacte.", num="Article %1.", order=("Échéance", "Jour Ouvré", "Loyer")),
    "german": dict(head="Überschrift des Artikels", law="Dieser Mietvertrag unterliegt § 5 des Bürgerlichen Gesetzbuchs.",
                   day=("Werktag", " bezeichnet einen Tag, an dem die Banken geöffnet sind."),
                   rent=("Miete", " bezeichnet den monatlich geschuldeten Betrag."),
                   term=("Laufzeit", " bezeichnet den in Ziffer 3 genannten Zeitraum."),
                   duty="Wir verpflichten uns, die Miete zu zahlen; der Mieter, der die Pflicht verletzt, meldet dies (Buchst. c).",
                   tc=("Der Mieter zahlt die Miete ", "jährlich", "monatlich", f" im Voraus an die Muster {GMBH}."),
                   sum="Der Jahresbetrag beläuft sich auf 12.500,50 Euro, fällig am 1. März 2031.",
                   header="Mietvertrag - Entwurf des Vermieters", comment="Bitte prüfen, ob dieses Datum stimmt.", num="Artikel %1",
                   order=("Laufzeit", "Miete", "Werktag")),
    "spanish": dict(head="Título del artículo", law="El presente contrato de arrendamiento se rige por el artículo 5 del Código Civil.",
                    day=("Día Hábil", " significa un día en que los bancos están abiertos."),
                    rent=("Renta", " significa el importe debido cada mes."), term=("Plazo", " significa el período indicado en la cláusula 3."),
                    duty="Nos comprometemos a pagar la Renta y el arrendatario que se marche lo notificará al arrendador (letra c).",
                    tc=("El arrendatario paga la Renta ", "anualmente", "mensualmente", " por adelantado a favor de la organización."),
                    sum="El importe anual es de 12.500,50 euros, pagadero el 1 de marzo de 2031.",
                    header="Contrato de arrendamiento - borrador del arrendador", comment="Compruebe si esta fecha es correcta.",
                    num="Artículo %1", order=("Día Hábil", "Plazo", "Renta")),
    "portuguese": dict(head="Título do artigo", law="O presente contrato de arrendamento rege-se pelo artigo 5.º do Código Civil.",
                       day=("Dia Útil", " significa um dia em que os bancos estão abertos."),
                       rent=("Renda", " significa o montante devido em cada mês."),
                       term=("Prazo", " significa o período indicado na cláusula 3."),
                       duty="Obrigamo-nos a pagar a Renda, e o arrendatário que saia deve avisar o senhorio (alínea c).",
                       tc=("O arrendatário paga a Renda ", "anualmente", "mensalmente", " antecipadamente a favor da organização."),
                       sum="O montante anual é de 12.500,50 euros, a pagar em 1 de março de 2031.",
                       header="Contrato de arrendamento - minuta do senhorio", comment="Verifique se esta data está correta.",
                       num="Artigo %1", order=("Dia Útil", "Prazo", "Renda")),
    "polish": dict(head="Nagłówek artykułu", law="Niniejsza umowa najmu podlega art. 5 Kodeksu cywilnego.",
                   day=("Dzień Roboczy", " oznacza dzień, w którym banki są otwarte."),
                   rent=("Czynsz", " oznacza kwotę należną co miesiąc."), term=("Okres", " oznacza okres wskazany w ust. 3."),
                   duty="Zobowiązujemy się płacić Czynsz, a najemca, który się wyprowadza, zawiadamia wynajmującego (lit. c).",
                   tc=("Najemca płaci Czynsz ", "rocznie", "miesięcznie", " z góry na rzecz organizacji."),
                   sum="Kwota roczna wynosi 12 500,50 euro, płatna 1 marca 2031 r.", header="Umowa najmu - projekt wynajmującego",
                   comment="Proszę sprawdzić, czy ta data jest prawidłowa.", num="Artykuł %1", order=("Czynsz", "Dzień Roboczy", "Okres")),
    "finnish": dict(head="Artiklan otsikko", law="Tähän vuokrasopimukseen sovelletaan siviililain 5 artiklaa.",
                    day=("Pankkipäivä", " tarkoittaa päivää, jona pankit ovat auki."),
                    rent=("Vuokra", " tarkoittaa kuukausittain maksettavaa määrää."),
                    term=("Kausi", " tarkoittaa kohdassa 3 mainittua ajanjaksoa."),
                    duty="Sitoudumme maksamaan Vuokran, ja pois muuttava vuokralainen ilmoittaa siitä vuokranantajalle (kohta c).",
                    tc=("Vuokralainen maksaa Vuokran ", "vuosittain", "kuukausittain", " etukäteen järjestölle."),
                    sum="Vuotuinen määrä on 12 500,50 euroa, ja se erääntyy 1.3.2031.", header="Vuokrasopimus - vuokranantajan luonnos",
                    comment="Tarkista, onko tämä päivämäärä oikein.", num="%1 artikla", order=("Kausi", "Pankkipäivä", "Vuokra")),
    "hungarian": dict(head="A cikk címe", law="Erre a bérleti szerződésre a Polgári Törvénykönyv 5. cikke irányadó.",
                      day=("Munkanap", " olyan nap, amelyen a bankok nyitva tartanak."), rent=("Bérleti Díj", " a havonta esedékes összeg."),
                      term=("Időtartam", " a 3. pontban meghatározott időszak."),
                      duty="Vállaljuk a Bérleti Díj megfizetését, és a távozó bérlő erről értesíti a bérbeadót (c pont).",
                      tc=("A bérlő a Bérleti Díjat ", "évente", "havonta", " előre fizeti meg a szervezetnek."),
                      sum="Az éves összeg 12 500,50 euró, amely 2031. március 1-jén esedékes.",
                      header="Bérleti szerződés - a bérbeadó tervezete", comment="Kérjük, ellenőrizze, hogy ez a dátum helyes-e.",
                      num="%1. cikk", order=("Bérleti Díj", "Időtartam", "Munkanap")),
    "chinese": dict(head="条款标题", law="本租赁合同适用《民法典》第5条。", day=("营业日", "指银行营业的日期。"),
                    rent=("租金", "指每月应付的金额。"), term=("租期", "指第3条规定的期间。"),
                    duty="我方承诺支付租金，离开的承租人应当通知出租人（c项）。", tc=("承租人应当", "每年", "每月", "向该组织预付租金。"),
                    sum="年度金额为12,500.50欧元，应于2031年3月1日支付。", header="租赁合同 - 出租人草案", comment="请核对该日期是否正确。",
                    num="第%1条", order=("营业日", "租金", "租期")),
    "japanese": dict(head="条の見出し", law="本賃貸借契約は、民法第5条に準拠する。", day=("営業日", "とは、銀行が営業している日をいう。"),
                     rent=("賃料", "とは、毎月支払うべき金額をいう。"), term=("期間", "とは、第3条に定める期間をいう。"),
                     duty="当方は賃料を支払うことを約束し、退去する賃借人は賃貸人に通知する（c号）。",
                     tc=("賃借人は、賃料を", "毎年", "毎月", "、当該組織に前払いする。"),
                     sum="年額は12,500.50ユーロとし、2031年3月1日を支払期日とする。", header="賃貸借契約書 - 賃貸人案",
                     comment="この日付が正しいか確認してください。", num="第%1条", order=("営業日", "賃料", "期間")),
}
TYPES = "application/vnd.openxmlformats-officedocument.wordprocessingml."
PARTS = (("header1", "header"), ("comments", "comments"), ("numbering", "numbering"), ("settings", "settings"))
CT = "".join(f'<Override PartName="/word/{n}.xml" ContentType="{TYPES}{k}+xml"/>' for n, k in PARTS)
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/'
        '2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{REL}{k}" Target="{n}.xml"/>'
                                         for i, (n, k) in enumerate((("styles", "styles"), *PARTS), 1)) + "</Relationships>")


def part(tag, inner):
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:{tag} {NSW}>{inner}</w:{tag}>'


def source(path):
    def defined(d):
        return f'<w:p>{t("“") + t(d[0], True) + t("”" + d[1])}</w:p>'
    mark, e = 'w:author="A" w:date="2030-01-01T00:00:00Z"', EN
    body = (f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>{t(e["head"])}</w:p>'
            f'<w:p>{t(e["law"])}</w:p>' + defined(e["day"]) + defined(e["rent"]) + defined(e["term"]) + f'<w:p>{t(e["duty"])}</w:p>'
            f'<w:p>{t(e["tc"][0])}<w:del w:id="1" {mark}><w:r><w:delText>{e["tc"][1]}</w:delText></w:r></w:del>'
            f'<w:ins w:id="2" {mark}>{t(e["tc"][2])}</w:ins>{t(e["tc"][3])}</w:p>'
            f'<w:p><w:commentRangeStart w:id="0"/>{t(e["sum"])}<w:commentRangeEnd w:id="0"/>'
            '<w:r><w:commentReference w:id="0"/></w:r></w:p>')
    docx(path, body, extra_ct=CT, styles=part(
        "styles", '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="en-GB" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr>'
        '</w:rPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'),
        extra_parts={"word/_rels/document.xml.rels": RELS, "word/header1.xml": part("hdr", f'<w:p>{t(e["header"])}</w:p>'),
                     "word/settings.xml": part("settings", '<w:themeFontLang w:val="en-GB"/>'),
                     "word/comments.xml": part("comments", f'<w:comment w:id="0" {mark}><w:p>{t(e["comment"])}</w:p></w:comment>'),
                     "word/numbering.xml": part(
                         "numbering", '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/>'
                         f'<w:lvlText w:val="{e["num"]}"/></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>')})


def fill(notes, tr):
    """The operator's notes: every paragraph in `tr`, each definition declared and its term bold, each piece of the change its own segment."""
    rows = json.loads(notes.read_text(encoding="utf-8"))
    said = [tr["head"], tr["law"], tr["day"], tr["rent"], tr["term"], tr["duty"], tr["tc"], tr["sum"]]
    assert len(rows) == len(said), len(rows)
    for e, v in zip(rows, said):
        if isinstance(v, str):
            e["en"] = v
        elif len(v) == 2:
            e["en"], a, e["role"] = f"“{v[0]}”{v[1]}", 1 + len(v[0]), "definition"
            e["en_runs"] = [{"start": 0, "end": 1, "bold": False}, {"start": 1, "end": a, "bold": True},
                            {"start": a, "end": len(e["en"]), "bold": False}]
        else:
            e["en"], e["en_deleted"] = v[0] + v[2] + v[3], v[1]
            e["en_segments"] = [{"type": "regular", "en": v[0]}, {"type": "del", "en": v[1] + ZW}, {"type": "ins", "en": ZW + v[2]},
                                {"type": "regular", "en": v[3]}]
    notes.write_bytes(json.dumps(rows, ensure_ascii=False, indent=1).encode("utf-8"))


def pipeline(lang, tr, name, header=None):
    d = work(name, lang)
    src, notes, word = d / "src.docx", d / "paragraphs.json", d / "final" / "word"
    source(src)
    log = {}

    def step(label, script, *argv):
        log[label] = run(script, *argv)
    step("2", "extract_paragraphs.py", src, notes)
    fill(notes, tr)
    try:
        file_receipt(notes, TREE)
    except RuntimeError as exc:
        log["receipt"] = (1, str(exc))
    step("4b", "validate_translations.py", notes)
    x = word / "document.xml"
    step("5", "apply_translations_textmatch.py", src, notes, x)
    if not x.is_file():
        return d, log
    step("6", "post_process.py", x, "--fix", "--variant", args.variant, "--paragraphs", notes)
    step("7", "reorder_definitions.py", x, "--notes", notes)
    step("8a plain", "translate_numbering.py", src, word / "numbering.xml")
    (d / "custom.json").write_text(json.dumps({EN["num"]: tr["num"]}, ensure_ascii=False), encoding="utf-8")
    step("8a", "translate_numbering.py", src, word / "numbering.xml", "--custom", d / "custom.json")
    hf = d / "headers_footers.json"
    step("8b extract", "translate_headers_footers.py", src, "--extract", hf)
    rows = json.loads(hf.read_text(encoding="utf-8"))
    for e in rows:
        e["en"] = header or tr["header"]
    hf.write_bytes(json.dumps(rows, ensure_ascii=False).encode("utf-8"))
    step("8b legacy", "translate_headers_footers.py", src, d / "final", "--language", "dutch")
    step("8b", "translate_headers_footers.py", src, d / "final", "--apply", hf)
    ct = d / "comments_translations.json"
    ct.write_bytes(json.dumps({"0": tr["comment"]}, ensure_ascii=False).encode("utf-8"))
    step("8c", "translate_comments.py", src, d / "final", "--translations", ct)
    step("9", "quality_check.py", x, "--with-source", notes, "--variant", args.variant, "--aux-dir", d / "final", "--original", src, "--verbose")
    out = d / "out.docx"
    step("10", "repack_docx.py", src, x, out, "--paragraphs", notes, "--variant", args.variant, "--numbering", word / "numbering.xml",
         "--comments", word / "comments.xml", "--headers-footers-dir", d / "final")
    step("11a", "verify_diligence.py", d, "--docx", out, "--orig-docx", src, "--variant", args.variant, "--mode", "workspace")
    return d, log


only = [x for x in args.only.split(",") if x] or list(TR)
first = only[0]
JOBS = {lang: (lang, TR[lang], "p-" + lang) for lang in only}
JOBS["left-body"] = (first, dict(TR[first], duty=EN["duty"]), "left-body")
JOBS["left-header"] = (first, TR[first], "left-header", EN["header"] + ", which is not final")
JOBS["left-deleted"] = (first, dict(TR[first], tc=(TR[first]["tc"][0], "which is due", *TR[first]["tc"][2:])), "left-deleted")
with ThreadPoolExecutor(4) as pool:     # each in its own folder, so four at a time
    RUNS = dict(zip(JOBS, pool.map(lambda job: pipeline(*job), JOBS.values())))
for lang in only:
    tr = TR[lang]
    d, log = RUNS[lang]
    out = d / "out.docx"
    if not ok(f"P1 {lang}: delivered", out.is_file(), {k: v[1][-500:] for k, v in log.items() if v[0]}):
        continue
    z = zipfile.ZipFile(out)
    defs = {v[0]: f"“{v[0]}”{v[1]}" for v in (tr["day"], tr["rent"], tr["term"])}
    tc = tr["tc"]
    want = [(tr["head"],) * 2, (tr["law"],) * 2] + [(defs[k],) * 2 for k in tr["order"]] + [
        (tr["duty"],) * 2, (tc[0] + tc[2] + tc[3], tc[0] + tc[1] + tc[3]), (tr["sum"],) * 2]
    got = readings(z.read("word/document.xml"))
    ok(f"P2 {lang}: every paragraph, accepted and rejected, as it was written, the definitions in the order of the language",
       got == want, [(a, b) for a, b in zip(got, want) if a != b])
    ok(f"P3 {lang}: header, comment and numbering in the language",
       texts(z.read("word/header1.xml")) == [tr["header"]] and tr["comment"] in z.read("word/comments.xml").decode("utf-8")
       and f'w:val="{tr["num"]}"' in z.read("word/numbering.xml").decode("utf-8"))
    tags = [x for n in ("word/styles.xml", "word/settings.xml")
            for x in re.findall(r"<w:(?:lang|themeFontLang)[^>]*>", z.read(n).decode("utf-8"))]
    east = lang in ("chinese", "japanese")
    ok(f"P4 {lang}: the file says it is in {TAGS[lang]}", len(tags) == 2 and all(
        f'w:val="{TAGS[lang]}"' in x and (f'w:eastAsia="{TAGS[lang]}"' in x) == east for x in tags), tags)
    ok(f"P5 {lang}: skill Step 9 finds nothing", log["9"][0] == 0, log["9"][1][:1500])
    ok(f"P6 {lang}: the audit at Step 11a fails nothing and names the direction",
       "[FAIL]" not in log["11a"][1] and f"into {lang}" in log["11a"][1], log["11a"][1])
    ok(f"P7 {lang}: numbering without a rendering stops, and names what is left",
       log["8a plain"][0] == 1 and f"'{EN['num']}'" in log["8a plain"][1], log["8a plain"][1])
    ok(f"P8 {lang}: the dictionaries into English are not used on it, and the header script says which language to write",
       "NOT SUPPORTED" in log["8b legacy"][1] and f"into {lang}" in log["8b extract"][1], log["8b legacy"][1])
    if lang == first:
        # =====================================================================================================
        print("ARM E - what is left as the English source is named")
        # =====================================================================================================
        rows = json.loads((d / "headers_footers.json").read_text(encoding="utf-8"))
        for e in rows:
            e["en"] = None
        (d / "unfilled.json").write_bytes(json.dumps(rows, ensure_ascii=False).encode("utf-8"))
        rc, o = run("translate_headers_footers.py", d / "src.docx", d / "left" / "final", "--apply", d / "unfilled.json")
        ok("E1 a header left as it is", "LEFT AS THE ENGLISH SOURCE" in o and "header1.xml, paragraph 0" in o, o)
        (d / "same.json").write_bytes(json.dumps({"0": EN["comment"]}).encode("utf-8"))
        rc, o = run("translate_comments.py", d / "src.docx", d / "final", "--translations", d / "same.json")
        ok("E2 a comment left in English", "LEFT AS THE ENGLISH SOURCE" in o and "'0'" in o, o)
        rc, o = run("translate_comments.py", d / "src.docx", "--list", "--notes", d / "paragraphs.json")
        ok("E3 --list --notes says which language to write, and still lists",
           f"into {lang}" in o and "already in\nEnglish" not in o and EN["comment"] in o, o)

print("ARM C, through the pipeline - a sentence left in English is refused, and nothing is delivered")
d, log = RUNS["left-body"]
ok("C5 in the body: named at Step 4b", "LEFT AS THE ENGLISH SOURCE" in log["4b"][1] and "idx 5" in log["4b"][1], log["4b"][1])
ok("C6 found at Step 9, exit 2", log.get("9", (0, ""))[0] == 2 and "English remnant" in log["9"][1], log.get("9"))
ok("C7 refused at Step 10, nothing written", log.get("10", (0, ""))[0] != 0 and "REMNANT" in log["10"][1]
   and not (d / "out.docx").exists(), log.get("10", ("", ""))[1][-900:])
d, log = RUNS["left-header"]
ok("C8 in a header alone", not (d / "out.docx").exists() and "header1.xml" in log["10"][1], log["10"][1][-900:])
d, log = RUNS["left-deleted"]
ok("C9 in a struck-through text", not (d / "out.docx").exists() and "REMNANT" in log["10"][1], log["10"][1][-900:])

print("=" * 110 + f"\nINTO TARGET [{args.variant}]: {CHECKED} check(s), {len(FAIL)} failure(s)\n" + "=" * 110)
for f in FAIL:
    print("  FAIL ", f)
sys.exit(1 if FAIL else 0)
