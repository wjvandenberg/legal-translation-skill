# -*- coding: utf-8 -*-
"""PHASE 5, STEP 2 - ONE CONTRACT MADE UP IN ENGLISH, TWO PAGES, INTO EACH OF THE ELEVEN LANGUAGES, THROUGH EVERY SCRIPT.

It carries what has gone wrong in real documents before: a definitions section, a whole paragraph that is a tracked
deletion, a changed word in mid-sentence, a comment on three words, a footnote, a table, a header and a footer with page
fields, automatic numbering, a highlighted date and a link. The operator's notes are written the way skill Step 4 asks.

  K1  delivered                              K5  the highlight, the link, the comment and the footnote mark on the right words
  K2  every paragraph, accepted and rejected, word for word as written, the definitions in the language's order
  K3  the table, the footnote, the comment, the header, the footer with its live page fields, and the numbering
  K4  the defined terms bold, and nothing else in those paragraphs
  K6  skill Step 9 finds nothing             K7  the audit at skill Step 11a fails nothing
  K9  every link id the delivered parts use is one the delivered file defines: without it no Word program opens the file
  K10 the same INTO ENGLISH, on one invented Dutch sentence with a link - Wouter's one exception to "nothing into English changes"
  K8  AN ENGLISH SENTENCE LEFT BEHIND IS FOUND: in the footnote, the table and the struck paragraph it stops the delivery; a
      body sentence with no marker word in it is named at skill Step 4b by its number, as skill Step 4d tells. The kept English names ("Unfair Contract Terms Act 1977", "Courts of England and Wales") pass in every language

    uv run --with lxml python tests/test_into_contract.py [--variant us] [--only dutch,japanese] [--keep FOLDER]

Every text is invented, and the translations were written for this test. No reader has judged the Chinese and Japanese.
"""
import argparse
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

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lxml import etree  # noqa: E402
from make_fixtures import CONTENT_TYPES, RELS as TOP, W as NSW, _member  # noqa: E402
from read_receipt import file_receipt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--only", default="")
ap.add_argument("--keep", default="", help="write each source and delivered file here, to look at its pages")
args = ap.parse_args()
TREE = ROOT / args.variant
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
S = TREE / "scripts"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
ZW, NB = chr(0x200B), chr(0xA0)
CHECKED, FAIL = 0, []

# ONE LINE PER TEXT, the same 31 in each language. Marks: *bold*, {h:highlight}, {l:link}, {c:comment on these words},
# {n:a footnote mark after these words}, {d:struck}{i:inserted}; a line wholly in {d:} is a deleted paragraph.
KEYS = ("title made recital h1 fee services term day h2 manual repair inspect gone h3 sum t1 t2 t3 t4 t5 t6 t7 t8 t9 h4 "
        "effort law signed note comment header footer num").split()
DEFS = ("fee", "services", "term", "day")
CELLS = [f"t{i}" for i in range(1, 10)]
TEXT = {
    "english": """AGREEMENT ON UPKEEP
This agreement is made between the Owner and the Contractor on {h:1 March 2031}.
The Owner has bought four cooling units; it wishes to have them maintained.
Definitions
“*Fee*” means the amount stated in Article 3.
“*Services*” means the maintenance of the cooling units.
“*Term*” means a period of five years from the date of this agreement.
“*Working Day*” means a day on which the banks are open.
The Services
The Contractor performs the Services as described in {l:the maintenance manual} and keeps a record of each visit.
The Contractor repairs a fault {c:within ten Working Days} after the Owner has reported it.
The Contractor inspects the cooling units {d:every year}{i:every quarter} and reports to the Owner in writing.
{d:The Owner may end this agreement at any time without giving a reason.}
The Fee
The Fee is {n:@12,500.50} per year, excluding value added tax.
Unit
Place
Fee per year
Unit 1
Engine room
@3,125.25
Unit 2
Roof of the building
@9,375.25
Liability and law
Each party uses its best efforts to limit the damage.
The Unfair Contract Terms Act 1977 applies, and the Courts of England and Wales have jurisdiction.
Signed in two originals, one for each party.
The Fee is indexed on 1 January of each year.
Please ask the Owner whether ten days is enough.
Agreement on upkeep - draft
Confidential\tPage <<PAGE>> of <<NUMPAGES>>
Article %1""",
    "dutch": """OVEREENKOMST OVER ONDERHOUD
Deze overeenkomst is gesloten tussen de Eigenaar en de Opdrachtnemer op {h:1 maart 2031}.
De Eigenaar heeft vier koelinstallaties gekocht; hij wenst deze te laten onderhouden.
Definities
“*Vergoeding*” betekent het in artikel 3 genoemde bedrag.
“*Diensten*” betekent het onderhoud van de koelinstallaties.
“*Looptijd*” betekent een periode van vijf jaar vanaf de datum van deze overeenkomst.
“*Werkdag*” betekent een dag waarop de banken geopend zijn.
De Diensten
De Opdrachtnemer verricht de Diensten zoals beschreven in {l:het onderhoudshandboek} en houdt van elk bezoek een verslag bij.
De Opdrachtnemer herstelt een storing {c:binnen tien Werkdagen} nadat de Eigenaar die heeft gemeld.
De Opdrachtnemer inspecteert de koelinstallaties {d:elk jaar}{i:elk kwartaal} en brengt de Eigenaar schriftelijk verslag uit.
{d:De Eigenaar kan deze overeenkomst op elk moment zonder opgaaf van redenen beëindigen.}
De Vergoeding
De Vergoeding bedraagt {n:@12.500,50} per jaar, exclusief btw.
Installatie
Plaats
Vergoeding per jaar
Installatie 1
Machinekamer
@3.125,25
Installatie 2
Dak van het gebouw
@9.375,25
Aansprakelijkheid en recht
Elke partij spant zich naar beste vermogen in (best efforts) om de schade te beperken.
De Unfair Contract Terms Act 1977 (de Engelse wet over oneerlijke bedingen) is van toepassing en de Courts of England and Wales zijn bevoegd.
Getekend in twee originelen, één voor elke partij.
De Vergoeding wordt op 1 januari van elk jaar geïndexeerd.
Graag bij de Eigenaar navragen of tien dagen genoeg is.
Overeenkomst over onderhoud - concept
Vertrouwelijk\tPagina <<PAGE>> van <<NUMPAGES>>
Artikel %1""",
    "italian": """CONTRATTO DI MANUTENZIONE
Il presente contratto è stipulato tra il Proprietario e l'Appaltatore il {h:1° marzo 2031}.
Il Proprietario ha acquistato quattro gruppi frigoriferi e intende affidarne la manutenzione.
Definizioni
“*Corrispettivo*” indica l'importo indicato all'articolo 3.
“*Servizi*” indica la manutenzione dei gruppi frigoriferi.
“*Durata*” indica un periodo di cinque anni dalla data del presente contratto.
“*Giorno Lavorativo*” indica un giorno in cui le banche sono aperte.
I Servizi
L'Appaltatore esegue i Servizi come descritto nel {l:manuale di manutenzione} e tiene un registro di ogni visita.
L'Appaltatore ripara un guasto {c:entro dieci Giorni Lavorativi} dalla segnalazione del Proprietario.
L'Appaltatore ispeziona i gruppi frigoriferi {d:ogni anno}{i:ogni trimestre} e riferisce per iscritto al Proprietario.
{d:Il Proprietario può recedere dal presente contratto in qualsiasi momento senza indicarne il motivo.}
Il Corrispettivo
Il Corrispettivo è di {n:@12.500,50} all'anno, IVA esclusa.
Gruppo
Luogo
Corrispettivo annuo
Gruppo 1
Sala macchine
@3.125,25
Gruppo 2
Tetto dell'edificio
@9.375,25
Responsabilità e legge applicabile
Ciascuna parte si adopera al meglio delle proprie possibilità (best efforts) per limitare il danno.
Si applica lo Unfair Contract Terms Act 1977 (legge inglese sulle clausole abusive) e sono competenti le Courts of England and Wales.
Firmato in due originali, uno per ciascuna parte.
Il Corrispettivo è indicizzato il 1° gennaio di ogni anno.
Chiedere al Proprietario se dieci giorni sono sufficienti.
Contratto di manutenzione - bozza
Riservato\tPagina <<PAGE>> di <<NUMPAGES>>
Articolo %1""",
    "french": """CONTRAT DE MAINTENANCE
Le présent contrat est conclu entre le Propriétaire et le Prestataire le {h:1er mars 2031}.
Le Propriétaire a acheté quatre groupes froids~; il souhaite en confier la maintenance.
Définitions
«~*Redevance*~» désigne le montant indiqué à l'article 3.
«~*Prestations*~» désigne la maintenance des groupes froids.
«~*Durée*~» désigne une période de cinq ans à compter de la date du présent contrat.
«~*Jour Ouvré*~» désigne un jour où les banques sont ouvertes.
Les Prestations
Le Prestataire exécute les Prestations telles que décrites dans {l:le manuel de maintenance} et tient un registre de chaque visite.
Le Prestataire répare une panne {c:dans les dix Jours Ouvrés} suivant son signalement par le Propriétaire.
Le Prestataire inspecte les groupes froids {d:chaque année}{i:chaque trimestre} et en rend compte par écrit au Propriétaire.
{d:Le Propriétaire peut résilier le présent contrat à tout moment sans en indiquer le motif.}
La Redevance
La Redevance est de {n:12~500,50~euros} par an, hors taxe sur la valeur ajoutée.
Groupe
Lieu
Redevance annuelle
Groupe 1
Salle des machines
3~125,25~euros
Groupe 2
Toit du bâtiment
9~375,25~euros
Responsabilité et droit applicable
Chaque partie met tout en œuvre (best efforts) pour limiter le dommage.
Le Unfair Contract Terms Act 1977 (loi anglaise sur les clauses abusives) s'applique et les Courts of England and Wales sont compétentes.
Signé en deux originaux, un pour chaque partie.
La Redevance est indexée le 1er janvier de chaque année.
Veuillez demander au Propriétaire si dix jours suffisent.
Contrat de maintenance - projet
Confidentiel\tPage <<PAGE>> sur <<NUMPAGES>>
Article %1.""",
    "german": """WARTUNGSVERTRAG
Dieser Vertrag wird zwischen dem Eigentümer und dem Auftragnehmer am {h:1. März 2031} geschlossen.
Der Eigentümer hat vier Kälteanlagen gekauft; er möchte sie warten lassen.
Begriffsbestimmungen
„*Entgelt*“ bezeichnet den in Artikel 3 genannten Betrag.
„*Leistungen*“ bezeichnet die Wartung der Kälteanlagen.
„*Laufzeit*“ bezeichnet einen Zeitraum von fünf Jahren ab dem Datum dieses Vertrags.
„*Arbeitstag*“ bezeichnet einen Tag, an dem die Banken geöffnet sind.
Die Leistungen
Der Auftragnehmer erbringt die Leistungen wie {l:im Wartungshandbuch} beschrieben und führt über jeden Besuch Buch.
Der Auftragnehmer behebt eine Störung {c:innerhalb von zehn Arbeitstagen} nach der Meldung durch den Eigentümer.
Der Auftragnehmer prüft die Kälteanlagen {d:jedes Jahr}{i:jedes Quartal} und berichtet dem Eigentümer schriftlich.
{d:Der Eigentümer kann diesen Vertrag jederzeit ohne Angabe von Gründen kündigen.}
Das Entgelt
Das Entgelt beträgt {n:12.500,50 EUR} pro Jahr zuzüglich Umsatzsteuer.
Anlage
Ort
Entgelt pro Jahr
Anlage 1
Maschinenraum
3.125,25 EUR
Anlage 2
Dach des Gebäudes
9.375,25 EUR
Haftung und anwendbares Recht
Jede Partei bemüht sich nach besten Kräften (best efforts), den Schaden zu begrenzen.
Es gilt der Unfair Contract Terms Act 1977 (englisches Gesetz über missbräuchliche Klauseln); zuständig sind die Courts of England and Wales.
Unterzeichnet in zwei Originalen, eines für jede Partei.
Das Entgelt wird zum 1. Januar jedes Jahres indexiert.
Bitte den Eigentümer fragen, ob zehn Tage ausreichen.
Wartungsvertrag - Entwurf
Vertraulich\tSeite <<PAGE>> von <<NUMPAGES>>
Artikel %1""",
    "spanish": """CONTRATO DE MANTENIMIENTO
El presente contrato se celebra entre el Propietario y el Contratista el {h:1 de marzo de 2031}.
El Propietario ha comprado cuatro equipos de refrigeración y desea contratar su mantenimiento.
Definiciones
«*Precio*» significa el importe indicado en el artículo 3.
«*Servicios*» significa el mantenimiento de los equipos de refrigeración.
«*Plazo*» significa un período de cinco años desde la fecha del presente contrato.
«*Día Hábil*» significa un día en que los bancos están abiertos.
Los Servicios
El Contratista presta los Servicios según se describe en {l:el manual de mantenimiento} y lleva un registro de cada visita.
El Contratista repara una avería {c:en el plazo de diez Días Hábiles} desde que el Propietario la haya comunicado.
El Contratista inspecciona los equipos de refrigeración {d:cada año}{i:cada trimestre} e informa por escrito al Propietario.
{d:El Propietario podrá resolver el presente contrato en cualquier momento sin indicar el motivo.}
El Precio
El Precio es de {n:12.500,50 euros} al año, sin incluir el impuesto sobre el valor añadido.
Equipo
Lugar
Precio anual
Equipo 1
Sala de máquinas
3.125,25 euros
Equipo 2
Cubierta del edificio
9.375,25 euros
Responsabilidad y derecho aplicable
Cada parte emplea sus mejores esfuerzos (best efforts) para limitar el daño.
Se aplica la Unfair Contract Terms Act 1977 (ley inglesa sobre cláusulas abusivas) y son competentes las Courts of England and Wales.
Firmado en dos originales, uno para cada parte.
El Precio se actualiza el 1 de enero de cada año.
Pregunte al Propietario si bastan diez días.
Contrato de mantenimiento - borrador
Confidencial\tPágina <<PAGE>> de <<NUMPAGES>>
Artículo %1""",
    "portuguese": """CONTRATO DE MANUTENÇÃO
O presente contrato é celebrado entre o Proprietário e o Prestador em {h:1 de março de 2031}.
O Proprietário comprou quatro unidades de refrigeração e pretende contratar a sua manutenção.
Definições
“*Preço*” significa o montante indicado no artigo 3.º.
“*Serviços*” significa a manutenção das unidades de refrigeração.
“*Vigência*” significa um período de cinco anos a contar da data do presente contrato.
“*Dia Útil*” significa um dia em que os bancos estão abertos.
Os Serviços
O Prestador presta os Serviços conforme descrito {l:no manual de manutenção} e mantém um registo de cada visita.
O Prestador repara uma avaria {c:no prazo de dez Dias Úteis} após a comunicação do Proprietário.
O Prestador inspeciona as unidades de refrigeração {d:todos os anos}{i:todos os trimestres} e informa o Proprietário por escrito.
{d:O Proprietário pode fazer cessar o presente contrato a qualquer momento sem indicar o motivo.}
O Preço
O Preço é de {n:@12.500,50} por ano, sem imposto sobre o valor acrescentado.
Unidade
Local
Preço anual
Unidade 1
Casa das máquinas
@3.125,25
Unidade 2
Cobertura do edifício
@9.375,25
Responsabilidade e lei aplicável
Cada parte envida os seus melhores esforços (best efforts) para limitar o dano.
Aplica-se o Unfair Contract Terms Act 1977 (lei inglesa sobre cláusulas abusivas) e são competentes os Courts of England and Wales.
Assinado em dois originais, um para cada parte.
O Preço é atualizado em 1 de janeiro de cada ano.
Pergunte ao Proprietário se dez dias são suficientes.
Contrato de manutenção - minuta
Confidencial\tPágina <<PAGE>> de <<NUMPAGES>>
Artigo %1.º""",
    "polish": """UMOWA SERWISOWA
Niniejsza umowa zostaje zawarta pomiędzy Właścicielem a Wykonawcą w dniu {h:1 marca 2031 r.} i obowiązuje od tego dnia.
Właściciel nabył cztery agregaty chłodnicze i pragnie zlecić ich konserwację.
Definicje
„*Wynagrodzenie*” oznacza kwotę wskazaną w artykule 3.
„*Usługi*” oznacza konserwację agregatów chłodniczych.
„*Okres*” oznacza okres pięciu lat od dnia zawarcia niniejszej umowy.
„*Dzień Roboczy*” oznacza dzień, w którym banki są otwarte.
Usługi
Wykonawca świadczy Usługi zgodnie {l:z instrukcją konserwacji} i prowadzi rejestr każdej wizyty.
Wykonawca usuwa usterkę {c:w ciągu dziesięciu Dni Roboczych} od jej zgłoszenia przez Właściciela.
Wykonawca dokonuje przeglądu agregatów chłodniczych {d:co rok}{i:co kwartał} i składa Właścicielowi pisemny raport.
{d:Właściciel może rozwiązać niniejszą umowę w dowolnym czasie bez podania przyczyny.}
Wynagrodzenie
Wynagrodzenie wynosi {n:12 500,50 EUR} rocznie bez podatku od towarów i usług.
Agregat
Miejsce
Wynagrodzenie roczne
Agregat 1
Maszynownia
3 125,25 EUR
Agregat 2
Dach budynku
9 375,25 EUR
Odpowiedzialność i prawo właściwe
Każda ze stron dokłada wszelkich starań (best efforts), aby ograniczyć szkodę.
Zastosowanie ma Unfair Contract Terms Act 1977 (angielska ustawa o nieuczciwych postanowieniach), a właściwe są Courts of England and Wales.
Podpisano w dwóch oryginałach, po jednym dla każdej ze stron.
Wynagrodzenie jest waloryzowane 1 stycznia każdego roku.
Proszę zapytać Właściciela, czy dziesięć dni wystarczy.
Umowa serwisowa - projekt
Poufne\tStrona <<PAGE>> z <<NUMPAGES>>
Artykuł %1""",
    "finnish": """HUOLTOSOPIMUS
Tämä sopimus on tehty Omistajan ja Toimittajan välillä {h:1.3.2031} ja se tulee voimaan samana päivänä.
Omistaja on ostanut neljä jäähdytyslaitetta ja haluaa järjestää niiden huollon.
Määritelmät
”*Palvelumaksu*” tarkoittaa artiklassa 3 mainittua määrää.
”*Palvelut*” tarkoittaa jäähdytyslaitteiden huoltoa.
”*Sopimuskausi*” tarkoittaa viiden vuoden ajanjaksoa tämän sopimuksen päivämäärästä.
”*Arkipäivä*” tarkoittaa päivää, jona pankit ovat auki.
Palvelut
Toimittaja suorittaa Palvelut {l:huolto-oppaan} mukaisesti ja pitää kirjaa jokaisesta käynnistä.
Toimittaja korjaa vian {c:kymmenen Arkipäivän kuluessa} siitä, kun Omistaja on ilmoittanut siitä.
Toimittaja tarkastaa jäähdytyslaitteet {d:joka vuosi}{i:joka neljännesvuosi} ja raportoi Omistajalle kirjallisesti.
{d:Omistaja voi irtisanoa tämän sopimuksen milloin tahansa syytä ilmoittamatta.}
Palvelumaksu
Palvelumaksu on {n:12 500,50 euroa} vuodessa ilman arvonlisäveroa.
Laite
Paikka
Palvelumaksu vuodessa
Laite 1
Konehuone
3 125,25 euroa
Laite 2
Rakennuksen katto
9 375,25 euroa
Vastuu ja sovellettava laki
Kumpikin osapuoli tekee parhaansa (best efforts) vahingon rajoittamiseksi.
Sopimukseen sovelletaan lakia Unfair Contract Terms Act 1977 (Englannin laki kohtuuttomista sopimusehdoista), ja toimivaltaisia ovat Courts of England and Wales.
Allekirjoitettu kahtena alkuperäiskappaleena, yksi kummallekin osapuolelle.
Palvelumaksu sidotaan indeksiin vuosittain 1. tammikuuta.
Kysykää Omistajalta, riittääkö kymmenen päivää.
Huoltosopimus - luonnos
Luottamuksellinen\tSivu <<PAGE>> / <<NUMPAGES>>
%1 artikla""",
    "hungarian": """KARBANTARTÁSI SZERZŐDÉS
Ez a szerződés a Tulajdonos és a Vállalkozó között {h:2031. március 1.} napján jött létre.
A Tulajdonos négy hűtőberendezést vásárolt, és azok karbantartását kívánja megrendelni.
Fogalommeghatározások
„*Díj*” a 3. cikkben megjelölt összeg.
„*Szolgáltatások*” a hűtőberendezések karbantartása.
„*Időtartam*” a jelen szerződés keltétől számított ötéves időszak.
„*Munkanap*” olyan nap, amelyen a bankok nyitva tartanak.
A Szolgáltatások
A Vállalkozó a Szolgáltatásokat {l:a karbantartási kézikönyv} szerint végzi, és minden látogatásról nyilvántartást vezet.
A Vállalkozó a hibát {c:tíz Munkanapon belül} kijavítja azt követően, hogy a Tulajdonos bejelentette.
A Vállalkozó a hűtőberendezéseket {d:évente}{i:negyedévente} ellenőrzi, és erről írásban beszámol a Tulajdonosnak.
{d:A Tulajdonos a jelen szerződést bármikor, indokolás nélkül megszüntetheti.}
A Díj
A Díj {n:12 500,50 euró} évente, általános forgalmi adó nélkül.
Berendezés
Hely
Éves díj
1. berendezés
Gépház
3 125,25 euró
2. berendezés
Az épület teteje
9 375,25 euró
Felelősség és irányadó jog
Mindegyik fél minden tőle telhetőt megtesz (best efforts) a kár csökkentéséért.
A szerződésre az Unfair Contract Terms Act 1977 (a tisztességtelen feltételekről szóló angol törvény) irányadó, és a Courts of England and Wales rendelkeznek joghatósággal.
Aláírva két eredeti példányban, felenként egy példányban.
A Díj minden év január 1-jén indexálásra kerül.
Kérjük, kérdezze meg a Tulajdonost, hogy elég-e tíz nap.
Karbantartási szerződés - tervezet
Bizalmas\t<<PAGE>>. oldal, összesen <<NUMPAGES>>
%1. cikk""",
    "chinese": """维护协议
本协议由业主与承包商于{h:2031年3月1日}签订。
业主已购买四台制冷设备，并希望委托他人进行维护。
定义
“*费用*”指第3条所述的金额。
“*服务*”指制冷设备的维护。
“*期限*”指自本协议签订之日起五年的期间。
“*工作日*”指银行营业的日期。
服务
承包商应按照{l:维护手册}的说明提供服务，并记录每次到访情况。
承包商应在业主报告故障后{c:十个工作日内}予以修复。
承包商应{d:每年}{i:每季度}检查制冷设备，并向业主提交书面报告。
{d:业主可随时终止本协议，无需说明理由。}
费用
费用为每年{n:12,500.50欧元}，不含增值税。
设备
地点
年度费用
1号设备
机房
3,125.25欧元
2号设备
大楼屋顶
9,375.25欧元
责任与适用法律
各方应尽最大努力（best efforts）减少损失。
本协议适用Unfair Contract Terms Act 1977（英国关于不公平合同条款的法律），并由Courts of England and Wales管辖。
本协议签署正本两份，双方各执一份。
费用于每年1月1日按指数调整。
请询问业主十天是否足够。
维护协议 - 草案
保密\t第<<PAGE>>页，共<<NUMPAGES>>页
第%1条""",
    "japanese": """保守契約書
本契約は、所有者と受託者との間で、{h:2031年3月1日}に締結された。
所有者は冷却装置4台を購入し、その保守を委託することを希望する。
定義
「*報酬*」とは、第3条に定める金額をいう。
「*本業務*」とは、冷却装置の保守をいう。
「*契約期間*」とは、本契約の締結日から5年間をいう。
「*営業日*」とは、銀行が営業している日をいう。
本業務
受託者は、{l:保守マニュアル}の記載に従って本業務を行い、訪問ごとに記録を残す。
受託者は、所有者から故障の報告を受けた後、{c:10営業日以内に}これを修理する。
受託者は、冷却装置を{d:毎年}{i:四半期ごとに}点検し、所有者に書面で報告する。
{d:所有者は、理由を示すことなく、いつでも本契約を終了させることができる。}
報酬
報酬は、年額{n:12,500.50ユーロ}とし、付加価値税を含まない。
装置
設置場所
年間報酬
装置1
機械室
3,125.25ユーロ
装置2
建物の屋上
9,375.25ユーロ
責任及び準拠法
各当事者は、損害を抑えるために最善の努力（best efforts）を尽くす。
本契約にはUnfair Contract Terms Act 1977（不公正な契約条項に関する英国法）が適用され、Courts of England and Walesが管轄権を有する。
本契約書は正本2通に署名し、各当事者が1通を保有する。
報酬は、毎年1月1日に指数に応じて改定される。
10日で足りるかどうか、所有者に確認してください。
保守契約書 - 案
秘密\t<<PAGE>>／<<NUMPAGES>>ページ
第%1条""",
}
ORDER = dict(dutch="services term fee day", italian="fee term day services", french="term day services fee", german="day fee term services",
             spanish="day term fee services", portuguese="day fee services term", polish="day term services fee",
             finnish="day fee services term", hungarian="fee term day services", chinese="fee services term day",
             japanese="fee services term day")
TEXT["french"] = TEXT["french"].replace("~", NB)
for lang, raw in list(TEXT.items()):
    rows = raw.replace("@", "EUR ").split("\n")      # a figure behind its currency code is never written here
    assert len(rows) == len(KEYS), (lang, len(rows), len(KEYS))
    TEXT[lang] = dict(zip(KEYS, rows))
EN = TEXT.pop("english")
PIECE = re.compile(r"\*([^*]+)\*|\{([a-z]):([^}]*)\}")


def pieces(s):
    """[(kind, text)]: kind '' plain, '*' bold, else the mark's letter."""
    out, at = [], 0
    for m in PIECE.finditer(s):
        out += [("", s[at:m.start()])] if m.start() > at else []
        out.append(("*", m.group(1)) if m.group(1) else (m.group(2), m.group(3)))
        at = m.end()
    return out + ([("", s[at:])] if at < len(s) else [])


def said(s, drop="d"):
    return "".join(x for k, x in pieces(s) if k != drop)


# --- the English source ------------------------------------------------------------------------------------------
MARK = 'w:author="A" w:date="2030-01-01T00:00:00Z"'


def r(s, pr="", tag="t"):
    return f'<w:r>{"<w:rPr>" + pr + "</w:rPr>" if pr else ""}<w:{tag} xml:space="preserve">{s}</w:{tag}></w:r>'


def para(s, ppr="", heading=False):
    if heading:
        ppr = '<w:keepNext/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' + ppr
    out, gone = "", [k for k, _ in pieces(s)] == ["d"]
    for k, x in pieces(s):
        out += {"": lambda: r(x, "<w:b/>" if heading else ""), "*": lambda: r(x, "<w:b/>"),
                "h": lambda: r(x, '<w:highlight w:val="yellow"/>'),
                "l": lambda: f'<w:hyperlink r:id="rIdL">{r(x, "<w:color w:val=" + chr(34) + "0563C1" + chr(34) + "/><w:u w:val=" + chr(34) + "single" + chr(34) + "/>")}</w:hyperlink>',
                "c": lambda: f'<w:commentRangeStart w:id="0"/>{r(x)}<w:commentRangeEnd w:id="0"/><w:r><w:commentReference w:id="0"/></w:r>',
                "n": lambda: r(x) + '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteReference w:id="1"/></w:r>',
                "d": lambda: f'<w:del w:id="{11 if gone else 12}" {MARK}>{r(x, tag="delText")}</w:del>',
                "i": lambda: f'<w:ins w:id="13" {MARK}>{r(x)}</w:ins>'}[k]()
    mark = f'<w:rPr><w:del w:id="14" {MARK}/></w:rPr>' if gone else ""
    return f'<w:p>{"<w:pPr>" + ppr + mark + "</w:pPr>" if ppr or mark else ""}{out}</w:p>'


TYPES = "application/vnd.openxmlformats-officedocument.wordprocessingml."
PARTS = (("header1", "header"), ("footer1", "footer"), ("comments", "comments"), ("numbering", "numbering"), ("footnotes", "footnotes"))
CT = "".join(f'<Override PartName="/word/{n}.xml" ContentType="{TYPES}{k}+xml"/>' for n, k in PARTS)
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/'
        '2006/relationships">' + "".join(f'<Relationship Id="rId{n}" Type="{REL}/{k}" Target="{n}.xml"/>' for n, k in (("styles", "styles"), *PARTS))
        + f'<Relationship Id="rIdL" Type="{REL}/hyperlink" Target="https://example.com/manual" TargetMode="External"/></Relationships>')


def part(tag, inner):
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:{tag} {NSW} xmlns:r="{REL}">{inner}</w:{tag}>'


def write(path, parts):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in {"[Content_Types].xml": CONTENT_TYPES.format(extra=CT), "_rels/.rels": TOP, **parts}.items():
            z.writestr(_member(name), data)


def field(code, shown):
    f = '<w:r><w:fldChar w:fldCharType="{}"/></w:r>'
    return f.format("begin") + f'<w:r><w:instrText xml:space="preserve"> {code} </w:instrText></w:r>' + f.format("separate") + r(shown) + f.format("end")


def source(path):
    e = EN
    border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="auto"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    cells = [f'<w:tc><w:tcPr><w:tcW w:w="3000" w:type="dxa"/></w:tcPr>{para(e[k])}</w:tc>' for k in CELLS]
    table = (f'<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/><w:tblBorders>{border}</w:tblBorders></w:tblPr><w:tblGrid>'
             + '<w:gridCol w:w="3000"/>' * 3 + "</w:tblGrid>" + "".join(f'<w:tr>{"".join(cells[i:i + 3])}</w:tr>' for i in (0, 3, 6)) + "</w:tbl>")
    left, right = e["footer"].split("\t")
    foot = (r(left) + '<w:r><w:tab/></w:r>' + r("Page ") + field("PAGE", "1") + r(" of ") + field("NUMPAGES", "2"))
    assert right == "Page <<PAGE>> of <<NUMPAGES>>"
    body = (para(e["title"], '<w:jc w:val="center"/>') + para(e["made"]) + para(e["recital"]) + para(e["h1"], heading=True)
            + "".join(para(e[k]) for k in DEFS) + para(e["h2"], heading=True) + para(e["manual"]) + para(e["repair"]) + para(e["inspect"])
            + para(e["gone"]) + para(e["h3"], "<w:pageBreakBefore/>", heading=True) + para(e["sum"]) + table + para(e["h4"], heading=True)
            + para(e["effort"]) + para(e["law"]) + para(e["signed"])
            + '<w:sectPr><w:headerReference w:type="default" r:id="rIdheader1"/><w:footerReference w:type="default" r:id="rIdfooter1"/>'
              '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
    write(path, {"word/document.xml": part("document", f"<w:body>{body}</w:body>"), "word/styles.xml": part(
        "styles", '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="MS Mincho" w:cs="Calibri"/>'
        '<w:sz w:val="22"/><w:lang w:val="en-GB" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
        '<w:spacing w:after="160"/></w:pPr></w:pPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'),
            "word/_rels/document.xml.rels": RELS, "word/header1.xml": part("hdr", para(e["header"])),
            "word/footer1.xml": part("ftr", f'<w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="9072"/></w:tabs></w:pPr>{foot}</w:p>'),
            "word/comments.xml": part("comments", f'<w:comment w:id="0" {MARK}>{para(e["comment"])}</w:comment>'),
            "word/footnotes.xml": part("footnotes", "".join(
                f'<w:footnote w:type="{k}" w:id="{i}"><w:p><w:r><w:{v}/></w:r></w:p></w:footnote>'
                for i, k, v in ((-1, "separator", "separator"), (0, "continuationSeparator", "continuationSeparator")))
                + f'<w:footnote w:id="1"><w:p><w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteRef/></w:r>{r(" ")}{r(e["note"])}</w:p></w:footnote>'),
            "word/numbering.xml": part("numbering", '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
                                       f'<w:lvlText w:val="{e["num"]}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="1418" w:hanging="1418"/></w:pPr>'
                                       '<w:rPr><w:b/></w:rPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>')})


# --- the operator -------------------------------------------------------------------------------------------------
def run(name, *argv):
    p = subprocess.run([sys.executable, str(S / name), *map(str, argv)], capture_output=True, env=ENV, timeout=600)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def fill(notes, tr):
    """The notes as skill Step 4 asks: a span for every bold term and for every word that carries a mark, with the run it comes from."""
    rows = json.loads(notes.read_text(encoding="utf-8"))
    body = [k for k in KEYS if k not in ("note", "comment", "header", "footer", "num")]
    assert len(rows) == len(body), (len(rows), len(body))
    for e, k in zip(rows, body):
        src, out = pieces(EN[k]), pieces(tr[k])
        e["en"] = said(tr[k])
        if any(m in "di" and m for m, _ in out):
            e["en_deleted"] = "".join(x for m, x in out if m == "d")
            alone = len(out) == 1
            seg = {"": "regular", "d": "del", "i": "ins"}
            e["en_segments"] = [{"type": seg[m], "en": x if alone or not m else x + ZW if m == "d" else ZW + x} for m, x in out]
            continue
        if k in DEFS:
            e["role"] = "definition"
        if len(out) > 1:
            at, e["en_runs"] = 0, []
            for m, x in out:
                span = {"start": at, "end": at + len(x), "bold": m == "*"}
                if k not in DEFS:       # each span names the run whose look it carries, the plain words too
                    want = next(s for n, s in src if n == m)
                    span["source_run"] = next(i for i, q in enumerate(e["runs"]) if q["text"] == want)
                e["en_runs"].append(span)
                at += len(x)
    notes.write_bytes(json.dumps(rows, ensure_ascii=False, indent=1).encode("utf-8"))


WT = re.compile(r"(<w:t(?:\s[^>]*)?>)([^<]*)(</w:t>)")


def pipeline(lang, tr, d):
    (d / "final" / "word").mkdir(parents=True)
    src, notes, word, x = d / "src.docx", d / "paragraphs.json", d / "final" / "word", d / "final" / "word" / "document.xml"
    source(src)
    log = {}

    def step(label, script, *argv):
        log[label] = run(script, *argv)

    def save(name, data):
        (d / name).write_bytes(json.dumps(data, ensure_ascii=False).encode("utf-8"))
        return d / name
    step("1c", "source_language_markers.py", "--declare", "english", d, "--into", lang)
    step("2", "extract_paragraphs.py", src, notes)
    assert notes.is_file(), log["2"][1][-1500:]
    fill(notes, tr)
    file_receipt(notes, TREE)
    step("4b", "validate_translations.py", notes)
    step("4d", "lexicon_compliance.py", notes, "--stage", "pre-apply")
    step("5", "apply_translations_textmatch.py", src, notes, x)
    if not x.is_file():
        return log
    step("6", "post_process.py", x, "--fix", "--variant", args.variant, "--paragraphs", notes)
    step("7", "reorder_definitions.py", "--doc", x, "--notes", notes, "--styles", src, "--expected-defs", "4")
    step("8a", "translate_numbering.py", src, word / "numbering.xml", "--custom", save("custom.json", {EN["num"]: tr["num"]}))
    hf = d / "headers_footers.json"
    step("8b extract", "translate_headers_footers.py", src, "--extract", hf)
    rows = json.loads(hf.read_text(encoding="utf-8"))
    for e in rows:
        e["en"] = tr["header" if "header" in e["source"] else "footer"]
    save("headers_footers.json", rows)
    step("8b", "translate_headers_footers.py", src, d / "final", "--apply", hf)
    step("8c", "translate_comments.py", src, d / "final", "--translations", save("comments_translations.json", {"0": tr["comment"]}))
    save("footnotes_translations.json", {EN["note"]: tr["note"]})
    with zipfile.ZipFile(src) as z:      # skill Step 8d's own template
        raw = z.read("word/footnotes.xml").decode("utf-8")
    said_ = {EN["note"]: tr["note"]}
    (word / "footnotes.xml").write_bytes(WT.sub(lambda m: m.group(1) + said_.get(m.group(2), m.group(2)) + m.group(3), raw).encode("utf-8"))
    step("9", "quality_check.py", x, "--verbose", "--with-source", notes, "--variant", args.variant, "--aux-dir", d / "final", "--styles", src, "--original", src)
    step("10", "repack_docx.py", src, x, d / "out.docx", "--paragraphs", notes, "--variant", args.variant, "--numbering", word / "numbering.xml",
         "--headers-footers-dir", d / "final", "--comments", word / "comments.xml", "--footnotes", word / "footnotes.xml")
    step("11a", "verify_diligence.py", d, "--docx", d / "out.docx", "--orig-docx", src, "--variant", args.variant, "--mode", "workspace")
    return log


# --- what the delivered file says -----------------------------------------------------------------------------------
Q = f"{{{W}}}"


def reading(p):
    acc = rej = ""
    for e in p.iter(Q + "t", Q + "delText"):
        up = {a.tag for a in e.iterancestors()}
        acc += "" if Q + "del" in up else e.text or ""
        rej += "" if Q + "ins" in up else e.text or ""
    return acc, rej


def under(root, test):
    return "".join(e.text or "" for e in root.iter(Q + "t") if any(test(a) for a in e.iterancestors(Q + "r", Q + "hyperlink")))


def on(node, name):
    b = node.find(f"{Q}rPr/{Q}{name}")
    return b is not None and b.get(Q + "val") not in ("0", "false", "off", "none")


def commented(root):
    out, live = "", False
    for e in root.iter(Q + "commentRangeStart", Q + "commentRangeEnd", Q + "t"):
        live = {"commentRangeStart": True, "commentRangeEnd": False}.get(etree.QName(e).localname, live)
        out += (e.text or "") if live and e.tag == Q + "t" else ""
    return out


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'ok  ' if cond else 'FAIL'}  {label}" + ("" if cond else f"\n        {str(detail)[:1500]}"))
    if not cond:
        FAIL.append(label)
    return cond


TMP = Path(tempfile.mkdtemp(prefix="into2-"))
only = [x for x in args.only.split(",") if x] or list(TEXT)
JOBS = {lang: (lang, TEXT[lang], TMP / lang) for lang in only}
LEFT = {"gone": "in the struck paragraph", "note": "in the footnote", "t8": "in a table cell"}
first = only[0]
for k in (*LEFT, "repair"):
    JOBS["left " + k] = (first, dict(TEXT[first], **{k: EN[k] if k != "t8" else "The roof of the building, which is flat"}), TMP / ("left-" + k))
print("=" * 110 + f"\nPHASE 5, STEP 2 - ONE INVENTED CONTRACT INTO THE ELEVEN LANGUAGES   [{args.variant}]\n" + "=" * 110)
with ThreadPoolExecutor(4) as pool:     # each in its own folder, so four at a time
    LOGS = dict(zip(JOBS, pool.map(lambda j: pipeline(*j), JOBS.values())))
for lang in only:
    tr, d, log = TEXT[lang], TMP / lang, LOGS[lang]
    out = d / "out.docx"
    if args.keep:
        Path(args.keep).mkdir(parents=True, exist_ok=True)
        for f, n in ((d / "src.docx", "english.docx"), (out, f"{lang}.docx")):
            if f.is_file():
                (Path(args.keep) / n).write_bytes(f.read_bytes())
    if not ok(f"K1 {lang}: delivered", out.is_file(), {k: v[1][-900:] for k, v in log.items() if v[0]}):
        continue
    z = zipfile.ZipFile(out)
    root = etree.fromstring(z.read("word/document.xml"))
    order = [k for k in KEYS if k not in ("note", "comment", "header", "footer", "num") and k not in DEFS]
    at = order.index("h1") + 1
    order[at:at] = ORDER[lang].split()
    want = [(said(tr[k]), said(tr[k], "i")) for k in order]
    paras = list(root.iter(Q + "p"))
    got = [reading(p) for p in paras]
    ok(f"K2 {lang}: every paragraph, accepted and rejected, as written", got == want, [(a, b) for a, b in zip(got, want) if a != b] or (len(got), len(want)))
    texts = {n: [reading(p)[0] for p in etree.fromstring(z.read(f"word/{n}.xml")).iter(Q + "p") if reading(p)[0].strip()]
             for n in ("header1", "footer1", "comments", "footnotes")}
    foot = tr["footer"].replace("<<PAGE>>", "1").replace("<<NUMPAGES>>", "2").replace("\t", "")
    ftr = z.read("word/footer1.xml").decode("utf-8")
    ok(f"K3 {lang}: header, footer, comment, footnote and numbering", texts == dict(
        header1=[tr["header"]], footer1=[foot], comments=[tr["comment"]], footnotes=[" " + tr["note"]])
       and len(re.findall(r"<w:instrText[^>]*> (?:PAGE|NUMPAGES) <", ftr)) == 2 and len(re.findall(r"<w:tab/>", ftr)) == 1
       and f'w:val="{tr["num"]}"' in z.read("word/numbering.xml").decode("utf-8"), (texts, ftr[-900:]))
    bold = [under(p, lambda a: a.tag == Q + "r" and on(a, "b")) for p in paras[at:at + 4]]
    ok(f"K4 {lang}: the defined terms bold, and nothing else there", bold == [pieces(tr[k])[1][1] for k in ORDER[lang].split()], bold)
    marks = {k: next(x for m, x in pieces(tr[key]) if m == k) for k, key in (("h", "made"), ("l", "manual"), ("c", "repair"), ("n", "sum"))}
    noted = next(p for p in paras if p.find(f".//{Q}footnoteReference") is not None)
    before = "".join(e.text or "" for e in noted.iter(Q + "t", Q + "footnoteReference") if e.tag == Q + "t" and any(
        f.tag == Q + "r" and f.find(Q + "footnoteReference") is not None for f in e.getparent().itersiblings()))
    found = dict(h=under(root, lambda a: a.tag == Q + "r" and on(a, "highlight")), l=under(root, lambda a: a.tag == Q + "hyperlink"),
                 c=commented(root), n=marks["n"] if before.endswith(marks["n"]) else before)
    ok(f"K5 {lang}: highlight, link, comment and footnote mark on the right words", found == marks, (found, marks))
    ids = set(re.findall(r' Id="([^"]+)"', z.read("word/_rels/document.xml.rels").decode("utf-8")))
    used = set(re.findall(r' r:id="([^"]+)"', z.read("word/document.xml").decode("utf-8")))
    ok(f"K9 {lang}: every link id used is defined in the file", len(used) == 3 and used <= ids, (used, ids))
    ok(f"K6 {lang}: skill Step 9 finds nothing, skill Step 4b neither", log["9"][0] == 0 and log["4b"][0] == 0, log["9"][1][:1500] + log["4b"][1][-900:])
    ok(f"K7 {lang}: the audit at skill Step 11a fails nothing", "[FAIL]" not in log["11a"][1] and f"into {lang}" in log["11a"][1], log["11a"][1])
for k, where in LEFT.items():
    d, log = TMP / ("left-" + k), LOGS["left " + k]
    ok(f"K8 an English sentence left {where} is refused, and nothing is delivered",
       not (d / "out.docx").exists() and any("REMNANT" in v[1] for v in log.values()), log.get("10", ("", ""))[1][-900:])
# INTO ENGLISH (register A34; Wouter, 2026-12-17: "yes"): a link whose id is a word still points at its address.
d = TMP / "ids"
(d / "final" / "word").mkdir(parents=True)
write(d / "src.docx", {"word/document.xml": part("document", "<w:body>" + para("De huurder leest {l:de handleiding}") + "</w:body>"),
                       "word/styles.xml": part("styles", ""), "word/_rels/document.xml.rels": RELS, **{
                           f"word/{n}.xml": part({"header1": "hdr", "footer1": "ftr"}.get(n, n), "<w:p/>" if n in ("header1", "footer1") else "") for n, _k in PARTS}})
run("source_language_markers.py", "--declare", "dutch", d)
run("extract_paragraphs.py", d / "src.docx", d / "paragraphs.json")
rows = json.loads((d / "paragraphs.json").read_text(encoding="utf-8"))
rows[0].update(en="The tenant reads the manual", en_runs=[{"start": 0, "end": 17, "bold": False, "source_run": 0},
                                                           {"start": 17, "end": 27, "bold": False, "source_run": 1}])
(d / "paragraphs.json").write_text(json.dumps(rows), encoding="utf-8")
file_receipt(d / "paragraphs.json", TREE)
run("validate_translations.py", d / "paragraphs.json")
run("apply_translations_textmatch.py", d / "src.docx", d / "paragraphs.json", d / "final" / "word" / "document.xml")
rc, out = run("repack_docx.py", d / "src.docx", d / "final" / "word" / "document.xml", d / "out.docx", "--paragraphs", d / "paragraphs.json", "--variant", args.variant)
if ok("K10 into English: delivered", rc == 0 and (d / "out.docx").is_file(), out[-900:]):
    z = zipfile.ZipFile(d / "out.docx")
    ids = dict(re.findall(r' Id="([^"]+)"[^>]*Target="([^"]+)"', z.read("word/_rels/document.xml.rels").decode("utf-8")))
    used = re.findall(r' r:id="([^"]+)"', z.read("word/document.xml").decode("utf-8"))
    ok("K10 into English: the link still points at its address", len(used) == 1 and ids.get(used[0], "").startswith("https"), (used, ids))
log = LOGS["left repair"]
ok("K8 an English sentence left in the body is named at skill Step 4b", log["4b"][0] == 1 and re.search(
    r"LEFT AS THE ENGLISH SOURCE: 1 .*idx 10\b", log["4b"][1]), log["4b"][1][-900:])
print("=" * 110 + f"\nINTO CONTRACT [{args.variant}]: {CHECKED} check(s), {len(FAIL)} failure(s)\n" + "=" * 110)
for f in FAIL:
    print("  FAIL ", f)
sys.exit(1 if FAIL else 0)
