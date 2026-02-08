"""
Swiss Pattern Definitions
=========================
Regex patterns for identifying Swiss-specific personal and entity data
in legal documents across DE/FR/IT. Organized as:

  - DETECT patterns: data to anonymize (identifiers, names, addresses, etc.)
  - PRESERVE patterns: legal references to never touch (BGE, Art., courts)

Each pattern carries entity_type (for placeholder generation), priority
(higher = matched first to prevent partial matches), and examples.
"""

import re
from dataclasses import dataclass
from typing import List, Pattern, Tuple


@dataclass
class DetectPattern:
    """A pattern that identifies data to be anonymized."""
    name: str
    regex: Pattern
    entity_type: str   # person, company, address, financial, identifier, date, property, other
    priority: int      # higher = matched first
    description: str
    example: str


@dataclass
class PreservePattern:
    """A pattern that identifies data to NEVER anonymize."""
    name: str
    regex: Pattern
    description: str
    example: str


# ============================================================
# DETECT PATTERNS — data to anonymize
# ============================================================

SWISS_DETECT_PATTERNS: List[DetectPattern] = [

    # ---- UNIQUE IDENTIFIERS (highest priority) ----

    DetectPattern(
        name="ahv_number",
        regex=re.compile(r"756\.\d{4}\.\d{4}\.\d{2}"),
        entity_type="identifier",
        priority=100,
        description="AHV/AVS/OASI number (756.XXXX.XXXX.XX)",
        example="756.1234.5678.90",
    ),

    DetectPattern(
        name="uid",
        regex=re.compile(r"CHE-?\d{3}\.?\d{3}\.?\d{3}\b"),
        entity_type="company",
        priority=95,
        description="Unternehmens-Identifikationsnummer / IDE",
        example="CHE-123.456.789",
    ),

    DetectPattern(
        name="iban_ch",
        regex=re.compile(r"\bCH\d{2}\s?\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\s?\d{1}\b"),
        entity_type="financial",
        priority=90,
        description="Swiss IBAN",
        example="CH93 0076 2011 6238 5295 7",
    ),

    DetectPattern(
        name="iban_li",
        regex=re.compile(r"\bLI\d{2}\s?[\dA-Z]{4}\s?[\dA-Z]{4}\s?[\dA-Z]{4}\s?[\dA-Z]{4}\s?[\dA-Z]{1}\b"),
        entity_type="financial",
        priority=89,
        description="Liechtenstein IBAN (alphanumeric)",
        example="LI21 0881 0000 2324 013A A",
    ),

    DetectPattern(
        name="handelsregister_nr",
        regex=re.compile(r"\bCH-\d{3}\.\d\.\d{3}\.\d{3}-\d\b"),
        entity_type="company",
        priority=85,
        description="Handelsregister-Nummer / No RC",
        example="CH-270.3.015.123-4",
    ),

    # ---- FINANCIAL ----

    DetectPattern(
        name="swiss_account",
        regex=re.compile(r"\b\d{2}-\d{3,7}-\d{1}\b"),
        entity_type="financial",
        priority=75,
        description="PostFinance account number",
        example="80-2-2",
    ),

    DetectPattern(
        name="clearing_number",
        regex=re.compile(
            r"\b(?:BC|Clearing|Bankenclearing)[\s-]?"
            r"(?:Nr\.?\s?)?\d{3,5}\b",
            re.IGNORECASE,
        ),
        entity_type="financial",
        priority=70,
        description="Bank clearing number",
        example="BC 762",
    ),

    # ---- CONTACT ----

    DetectPattern(
        name="email",
        regex=re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b"),
        entity_type="other",
        priority=80,
        description="Email address",
        example="hans.mueller@example.ch",
    ),

    DetectPattern(
        name="phone_ch",
        regex=re.compile(
            r"(?:\+41|0041|0)\s?"
            r"(?:\(0\)\s?)?"
            r"\d{2}\s?\d{3}\s?\d{2}\s?\d{2}"
        ),
        entity_type="other",
        priority=78,
        description="Swiss phone number",
        example="+41 61 295 12 34",
    ),

    DetectPattern(
        name="url_nonlegal",
        regex=re.compile(
            r"https?://(?:www\.)?"
            r"(?!bger\.ch|admin\.ch|fedlex\.admin\.ch|swisslex\.ch|"
            r"weblaw\.ch|entscheidsuche\.ch|lexfind\.ch|legislation\.ch)"
            r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s)\"']*)?"
        ),
        entity_type="other",
        priority=60,
        description="Non-legal URL/website",
        example="https://www.example-firm.ch/team",
    ),

    # ---- ADDRESSES ----

    DetectPattern(
        name="street_de",
        regex=re.compile(
            r"\b[A-ZÄÖÜ][a-zäöüéèê]+(?:strasse|gasse|weg|rain|graben|ring|"
            r"platz|allee|promenade|quai|ufer|matte|halde|bühl|acker|feld|"
            r"steig|bergstrasse|haldenstrasse|mattweg)"
            r"\s+\d{1,4}\s?[a-zA-Z]?\b"
        ),
        entity_type="address",
        priority=58,
        description="German street address with number",
        example="Mühlbachstrasse 42",
    ),

    DetectPattern(
        name="street_fr",
        regex=re.compile(
            r"\b(?:[Rr]ue|[Aa]venue|[Cc]hemin|[Bb]oulevard|[Pp]lace|"
            r"[Rr]oute|[Qq]uai|[Pp]assage|[Aa]llée|[Ii]mpasse)\s+"
            r"(?:de\s+(?:la\s+)?|du\s+|des\s+|d')?[A-ZÉÈÊÀÂa-zéèêàâôûîï]"
            r"[a-zéèêàâôûîï-]*(?:\s+[A-ZÉÈÊÀÂa-zéèêàâôûîï][a-zéèêàâôûîï-]*)*"
            r"\s+\d{1,4}\s?[a-zA-Z]?\b"
        ),
        entity_type="address",
        priority=57,
        description="French street address with number",
        example="Rue de Lausanne 15",
    ),

    DetectPattern(
        name="street_it",
        regex=re.compile(
            r"\b(?:[Vv]ia|[Vv]iale|[Pp]iazza|[Cc]orso|[Ll]ungo|"
            r"[Cc]ontrada|[Vv]icolo)\s+"
            r"[A-ZÀÈÉÌÒÙa-zàèéìòù][a-zàèéìòù-]*"
            r"(?:\s+[A-ZÀÈÉÌÒÙa-zàèéìòù][a-zàèéìòù-]*)*"
            r"\s+\d{1,4}\s?[a-zA-Z]?\b"
        ),
        entity_type="address",
        priority=56,
        description="Italian street address with number",
        example="Via Nassa 15",
    ),

    DetectPattern(
        name="plz_city",
        regex=re.compile(
            r"\b(?:CH-?)?"
            r"([1-9]\d{3})"
            r"\s+"
            r"([A-ZÄÖÜÉÈÊ][a-zäöüéèêàâîïôûù]+(?:\s(?:bei|an|am|ob|im)\s"
            r"[A-ZÄÖÜ][a-zäöüéèêàâ]+)?)"
            r"\b"
        ),
        entity_type="address",
        priority=55,
        description="Swiss PLZ + city",
        example="4051 Basel",
    ),

    # ---- PROPERTY ----

    DetectPattern(
        name="grundbuch_ref",
        regex=re.compile(
            r"\b(?:GB|Grundbuch|[Rr]egistre\s+foncier|RF)\s+"
            r"[A-ZÄÖÜÉÈÊ][a-zäöüéèê]+(?:\s+[A-ZÄÖÜÉÈÊ][a-zäöüéèê]+)?"
            r"\s*(?:,?\s*(?:Nr\.?|Nummer|Blatt|Parzelle|[Ff]euille|"
            r"[Pp]arcelle|[Ff]olio)\s*\d+)+"
            r"\b",
            re.IGNORECASE,
        ),
        entity_type="property",
        priority=72,
        description="Grundbuch / Registre foncier reference",
        example="GB Basel Nr. 4567, Parzelle 890",
    ),

    DetectPattern(
        name="kataster_ref",
        regex=re.compile(
            r"\b(?:Kataster|Parzelle|Sektion|[Pp]arcelle|[Cc]adastre)"
            r"\s*(?:Nr\.?\s*)?\d+(?:\s*/\s*\d+)*\b",
            re.IGNORECASE,
        ),
        entity_type="property",
        priority=68,
        description="Kataster/cadastre/parcel reference",
        example="Parzelle Nr. 1234/5",
    ),

    # ---- DATES (only with personal context) ----

    DetectPattern(
        name="date_with_context",
        regex=re.compile(
            r"(?:geboren|geb\.|Geburtsdatum|birth|née?|nato|nata|"
            r"date\s+de\s+naissance|data\s+di\s+nascita)\s*"
            r"(?:am\s+|le\s+|il\s+|:\s*|,?\s*)"
            r"(\d{1,2}[\.\s/]\s?\d{1,2}[\.\s/]\s?\d{4})",
            re.IGNORECASE,
        ),
        entity_type="date",
        priority=65,
        description="Birth date with context marker (DE/FR/IT)",
        example="geboren am 15.03.1985",
    ),

    DetectPattern(
        name="date_dob_iso",
        regex=re.compile(
            r"(?:geboren|geb\.|Geburtsdatum|birth|née?|nato|nata)\s*"
            r"(?:am\s+|le\s+|il\s+|:\s*|,?\s*)"
            r"(\d{4}-\d{2}-\d{2})",
            re.IGNORECASE,
        ),
        entity_type="date",
        priority=64,
        description="Birth date in ISO format with context",
        example="Geburtsdatum: 1985-03-15",
    ),
]


# ============================================================
# PRESERVE PATTERNS — legal references to never anonymize
# ============================================================

SWISS_PRESERVE_PATTERNS: List[PreservePattern] = [

    # ---- CASE LAW ----

    PreservePattern(
        name="bge_reference",
        regex=re.compile(r"\bBGE\s+\d{1,3}\s+[IVX]+\s+\d+\b"),
        description="Bundesgerichtsentscheid (BGE 147 III 440)",
        example="BGE 147 III 440",
    ),

    PreservePattern(
        name="atf_reference",
        regex=re.compile(r"\bATF\s+\d{1,3}\s+[IVX]+\s+\d+\b"),
        description="Arrêt du Tribunal fédéral (French BGE)",
        example="ATF 147 III 440",
    ),

    PreservePattern(
        name="dtf_reference",
        regex=re.compile(r"\bDTF\s+\d{1,3}\s+[IVX]+\s+\d+\b"),
        description="Decisione del Tribunale federale (Italian BGE)",
        example="DTF 147 III 440",
    ),

    PreservePattern(
        name="bger_reference",
        regex=re.compile(r"\b\d[A-Z]_\d{1,4}/\d{4}\b"),
        description="Bundesgericht case number (4A_251/2023)",
        example="4A_251/2023",
    ),

    PreservePattern(
        name="bvger_reference",
        regex=re.compile(r"\b[A-Z]-\d{1,5}/\d{4}\b"),
        description="Bundesverwaltungsgericht case number",
        example="A-1234/2023",
    ),

    PreservePattern(
        name="cantonal_case_ref",
        regex=re.compile(
            r"\b(?:ZB|ZK|SB|SK|BEZ|AG|P|C|E|DG|GG|VB|VG)\s*"
            r"\d{4}\s*/?\s*\d{1,5}\b"
        ),
        description="Cantonal court case references",
        example="ZB 2023/42",
    ),

    # ---- STATUTORY REFERENCES ----

    PreservePattern(
        name="article_reference",
        regex=re.compile(
            r"\b[Aa]rt\.?\s+\d+\w?"
            r"(?:\s+(?:Abs|Ziff|lit|Bst|al|ch|cpv|let|n)\.\s*\d*\w?)*"
            r"(?:\s+(?:"
            # German abbreviations
            r"OR|ZGB|ZPO|StGB|SchKG|BGFA|IPRG|BV|GwG|FINMAG|"
            r"KAG|BankG|VVG|ATSG|BGG|VwVG|nDSG|DSG|URG|MSchG|PatG|"
            r"BEHG|FIDLEG|FINIG|GwV|BewG|VMWG|PrHG|UWG|KG|"
            r"ArG|ArGV|ParlG|PublG|BGÖ|MG|NDG|EG|RVOG|RVOV|"
            r"DBG|StHG|MWSTG|VStG|StG|BVG|AVIG|IVG|KVG|UVG|"
            r"AHVG|ELG|FZG|BVV2|EOG|"
            # French abbreviations
            r"CO|CC|CPC|CP|LP|LDIP|Cst|LBA|LFin|LFINMA|LPP|"
            r"LAVS|LAI|LAMal|LAA|LPers|LTF|LTAF|LTrans|"
            # Italian abbreviations
            r"CObl|CCS|CPP|LEF"
            r"))\b",
            re.IGNORECASE,
        ),
        description="Swiss statutory article references (all 3 languages)",
        example="Art. 97 Abs. 1 OR",
    ),

    PreservePattern(
        name="paragraph_reference",
        regex=re.compile(r"§\s*\d+\w?(?:\s+(?:Abs|Ziff|lit)\.\s*\d*\w?)*"),
        description="Paragraph references (§ 14 Abs. 2)",
        example="§ 14 Abs. 2",
    ),

    PreservePattern(
        name="sr_reference",
        regex=re.compile(r"\bSR\s+\d{3}\.\d{1,3}(?:\.\d{1,3})?\b"),
        description="Systematische Rechtssammlung number",
        example="SR 220",
    ),

    # ---- COURTS AND AUTHORITIES ----

    PreservePattern(
        name="federal_courts",
        regex=re.compile(
            r"\b(?:Bundesgericht|Tribunal\s+fédéral|Tribunale\s+federale|"
            r"Bundesverwaltungsgericht|Tribunal\s+administratif\s+fédéral|"
            r"Bundesstrafgericht|Tribunal\s+pénal\s+fédéral|"
            r"Bundespatentgericht|Tribunal\s+fédéral\s+des\s+brevets|"
            r"Eidg(?:enössisch)?\.\s*\w+gericht)\b",
            re.IGNORECASE,
        ),
        description="Swiss federal courts (DE/FR/IT)",
        example="Bundesgericht",
    ),

    PreservePattern(
        name="cantonal_courts",
        regex=re.compile(
            r"\b(?:"
            # German
            r"Obergericht|Kantonsgericht|Handelsgericht|"
            r"Appellationsgericht|Zivilgericht|Strafgericht|"
            r"Mietgericht|Arbeitsgericht|Sozialversicherungsgericht|"
            r"Verwaltungsgericht|Bezirksgericht|Kreisgericht|"
            r"Friedensrichter(?:amt)?|Schlichtungsbehörde|"
            # French
            r"Cour\s+(?:de\s+justice|suprême|d'appel|civile|pénale)|"
            r"Tribunal\s+(?:cantonal|civil|pénal|de\s+district|"
            r"de\s+commerce|des\s+baux|de\s+prud'hommes|"
            r"des\s+assurances)|"
            r"Justice\s+de\s+paix|"
            r"Autorité\s+de\s+conciliation|"
            # Italian
            r"Tribunale\s+(?:d'appello|cantonale|civile|penale|"
            r"di\s+commercio)|"
            r"Pretura|Giudice\s+di\s+pace"
            r")"
            r"(?:\s+(?:des\s+Kantons\s+|du\s+[Cc]anton\s+(?:de\s+)?)?"
            r"[A-ZÄÖÜÉÈÊ][\w-]+(?:\s*-\s*[\w]+)?)?\b",
            re.IGNORECASE,
        ),
        description="Cantonal and district courts (DE/FR/IT)",
        example="Zivilgericht Basel-Stadt",
    ),

    PreservePattern(
        name="authorities",
        regex=re.compile(
            r"\b(?:FINMA|ESTV|EStV|SECO|MROS|SIF|EFK|"
            r"Aufsichtskommission|Anwaltskammer|Ordre\s+des\s+avocats|"
            r"Eidg(?:enössische)?\s+(?:Steuer|Finanz|Zoll|Banken)"
            r"(?:verwaltung|kommission|behörde)?|"
            r"Handelsregisteramt|Grundbuchamt|Betreibungsamt|Konkursamt|"
            r"Office\s+(?:du\s+registre\s+du\s+commerce|des\s+poursuites|"
            r"des\s+faillites|du\s+registre\s+foncier)|"
            r"Kindes-?\s*und\s*Erwachsenenschutzbehörde|KESB|"
            r"APEA|Autorité\s+de\s+protection)\b",
            re.IGNORECASE,
        ),
        description="Swiss regulatory/administrative authorities (DE/FR/IT)",
        example="FINMA",
    ),

    # ---- LEGAL TERMS OF ART ----

    PreservePattern(
        name="legal_terms_de",
        regex=re.compile(
            r"\b(?:Klageschrift|Klageantwort|Klagebeantwortung|"
            r"Replik|Duplik|Rechtsbegehren|Rechtsschrift|"
            r"Berufung|Beschwerde|Revision|Einsprache|"
            r"Rechtsvorschlag|Rechtsöffnung|"
            r"Zahlungsbefehl|Betreibung|Konkurs|Nachlassstundung|"
            r"Klage|Widerklage|Streitverkündung|Nebenintervention|"
            r"Vorsorgliche\s+Massnahme[n]?|"
            r"Superprovisorische\s+Verfügung|"
            r"Editionsbegehren|Beweisabnahme|"
            r"Schlichtungsgesuch|Klagebewilligung|"
            r"Sachverhalt|Erwägungen|Dispositiv)\b",
            re.IGNORECASE,
        ),
        description="German legal terms of art",
        example="Klageschrift",
    ),

    PreservePattern(
        name="legal_terms_fr",
        regex=re.compile(
            r"\b(?:demande|[Rr]equête|[Rr]éponse|[Rr]éplique|[Dd]uplique|"
            r"[Cc]onclusions|[Mm]émoire|[Aa]ppel|[Rr]ecours|[Rr]évision|"
            r"[Oo]pposition|[Cc]ommandement\s+de\s+payer|"
            r"[Pp]oursuite|[Ff]aillite|[Ss]ursis\s+concordataire|"
            r"[Aa]ction|[Dd]emande\s+reconventionnelle|"
            r"[Mm]esures\s+provisionnelles|"
            r"[Mm]esures\s+superprovisionnelles|"
            r"[Rr]equête\s+de\s+conciliation|"
            r"[Aa]utorisation\s+de\s+procéder|"
            r"[Éé]tat\s+de\s+fait|[Cc]onsidérants|[Dd]ispositif)\b",
        ),
        description="French legal terms of art",
        example="requête de conciliation",
    ),

    PreservePattern(
        name="legal_terms_it",
        regex=re.compile(
            r"\b(?:[Pp]etizione|[Rr]isposta|[Rr]eplica|[Dd]uplica|"
            r"[Cc]onclusioni|[Aa]ppello|[Rr]icorso|[Rr]evisione|"
            r"[Oo]pposizione|[Pp]recetto\s+esecutivo|"
            r"[Ee]secuzione|[Ff]allimento|"
            r"[Mm]isure\s+cautelari|"
            r"[Ii]stanza\s+di\s+conciliazione|"
            r"[Ff]attispecie|[Cc]onsiderandi|[Dd]ispositivo)\b",
        ),
        description="Italian legal terms of art",
        example="istanza di conciliazione",
    ),

    # ---- LEGAL REFERENCE URLS ----

    PreservePattern(
        name="legal_urls",
        regex=re.compile(
            r"https?://(?:www\.)?"
            r"(?:bger\.ch|admin\.ch|fedlex\.admin\.ch|"
            r"swisslex\.ch|weblaw\.ch|entscheidsuche\.ch|"
            r"lexfind\.ch|legislation\.ch)\S*"
        ),
        description="Legal reference URLs",
        example="https://www.bger.ch/ext/eurospider/live/...",
    ),
]


# Known places that should generally NOT be anonymized
# (they appear in court names, statutory references, etc.)
# Can be overridden by adding them manually to the mapping.
KNOWN_PLACES: set = {
    # Country
    "Schweiz", "Suisse", "Svizzera", "Switzerland",
    # Cantonal capitals and major cities
    "Aarau", "Altdorf", "Appenzell", "Basel", "Bellinzona", "Bern",
    "Biel", "Chur", "Delémont", "Frauenfeld", "Freiburg", "Fribourg",
    "Genf", "Genève", "Glarus", "Herisau", "Lausanne", "Liestal",
    "Locarno", "Lugano", "Luzern", "Neuchâtel", "Sarnen", "Schaffhausen",
    "Schwyz", "Sion", "Sitten", "Solothurn", "St. Gallen", "Stans",
    "Thun", "Winterthur", "Zug", "Zürich",
}


# Legal terms that NER may misclassify as names
LEGAL_TERMS_NER_FILTER: set = {
    # Institutions
    "Bundesgericht", "Obergericht", "Kantonsgericht", "Handelsgericht",
    "FINMA", "KESB", "ESTV", "MROS", "SECO", "APEA",
    # Roles
    "Kanton", "Bund", "Eidgenossenschaft", "Confédération",
    "Kläger", "Beklagter", "Beschwerdeführer", "Beschwerdegegner",
    "Berufungskläger", "Berufungsbeklagter",
    "Staatsanwaltschaft", "Bezirksanwaltschaft",
    "Demandeur", "Défendeur", "Recourant", "Intimé",
    "Attore", "Convenuto", "Ricorrente",
    # Common procedural labels
    "Klägerschaft", "Beklagtenpartei", "Klägerin", "Beklagte",
}


def get_patterns(jurisdiction: str = "ch") -> Tuple[List[DetectPattern], List[PreservePattern]]:
    """
    Get detection and preservation patterns for a jurisdiction.

    Returns:
        (detect_patterns sorted by priority desc, preserve_patterns)
    """
    if jurisdiction == "ch":
        detect = sorted(SWISS_DETECT_PATTERNS, key=lambda p: p.priority, reverse=True)
        return detect, SWISS_PRESERVE_PATTERNS
    else:
        raise ValueError(
            f"Jurisdiction '{jurisdiction}' not yet supported. "
            f"Contributions welcome: add a patterns/{jurisdiction}.py module."
        )
