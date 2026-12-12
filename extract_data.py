#!/usr/bin/env python3
"""Extract formasi.xlsx -> data.js for the static site.

Usage:
    python3 extract_data.py            # reads formasi.xlsx, writes data.js
    python3 extract_data.py in.xlsx out.js

Only 8 columns are used (A-H); blank rows and columns I-N are ignored.
Labels are normalized for grouping but the raw region text is preserved.
"""
import json
import re
import sys
from collections import Counter
from datetime import datetime

import openpyxl

SRC = sys.argv[1] if len(sys.argv) > 1 else "formasi.xlsx"
DST = sys.argv[2] if len(sys.argv) > 2 else "data.js"


def clean(value):
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


PROVINCES = [
    ("Kepulauan Bangka Belitung", ["kepulauan bangka belitung", "bangka belitung", "babel", "pangkalpinang", "belitung", "belitong"]),
    ("Kepulauan Riau", ["kepulauan riau", "kepri", "batam", "tanjungpinang", "bintan", "karimun", "natuna", "anambas"]),
    ("DI Yogyakarta", ["di yogyakarta", "d.i. yogyakarta", "yogyakarta", "jogjakarta", "jogja", "diy", "sleman", "bantul", "gunungkidul", "kulon progo", "kulonprogo", "wates"]),
    ("DKI Jakarta", ["dki jakarta", "jakarta", "kepulauan seribu", "dki"]),
    ("Nusa Tenggara Barat", ["nusa tenggara barat", "ntb", "mataram", "lombok", "sumbawa", "bima", "dompu"]),
    ("Nusa Tenggara Timur", ["nusa tenggara timur", "ntt", "kupang", "flores", "sumba", "maumere", "ende", "larantuka", "atambua", "ruteng", "bajawa", "labuan bajo"]),
    ("Sumatera Utara", ["sumatera utara", "sumatra utara", "sumut", "medan", "binjai", "pematangsiantar", "tebing tinggi", "sibolga", "padang sidempuan", "deli serdang", "karo", "nias", "langkat", "asahan", "labuhanbatu", "labuhan batu", "tanjungbalai", "gunungsitoli"]),
    ("Sumatera Barat", ["sumatera barat", "sumatra barat", "sumbar", "padang", "bukittinggi", "payakumbuh", "solok", "padang panjang", "pariaman", "sawahlunto", "tanah datar", "pesisir selatan"]),
    ("Sumatera Selatan", ["sumatera selatan", "sumatra selatan", "sumsel", "palembang", "prabumulih", "lubuklinggau", "pagar alam", "ogan", "muara enim", "musi", "banyuasin", "lahat", "empat lawang"]),
    ("Kalimantan Barat", ["kalimantan barat", "kalbar", "pontianak", "singkawang", "sambas", "bengkayang", "landak", "sanggau", "sekadau", "melawi", "kapuas hulu", "ketapang", "kayong"]),
    ("Kalimantan Tengah", ["kalimantan tengah", "kalteng", "palangka raya", "palangkaraya", "sampit", "barito", "kotawaringin", "katingan", "guna mas", "murung", "seruyan", "sukamara", "lamandau"]),
    ("Kalimantan Selatan", ["kalimantan selatan", "kalsel", "banjarmasin", "banjarbaru", "tapin", "hulu sungai", "tanah laut", "tanah bumbu", "kotabaru", "barito kuala", "tabalong", "balangan"]),
    ("Kalimantan Timur", ["kalimantan timur", "kaltim", "samarinda", "balikpapan", "bontang", "tenggarong", "kutai", "berau", "paser", "penajam"]),
    ("Kalimantan Utara", ["kalimantan utara", "kaltara", "tarakan", "tanjung selor", "bulungan", "malinau", "nunukan", "tana tidung"]),
    ("Sulawesi Utara", ["sulawesi utara", "sulut", "manado", "bitung", "tomohon", "kotamobagu", "minahasa", "bolaang", "sangihe", "talaud"]),
    ("Sulawesi Tengah", ["sulawesi tengah", "sulteng", "palu", "donggala", "poso", "morowali", "banggai", "toli toli", "tolito", "buol", "parigi", "sigi", "tojo una"]),
    ("Sulawesi Barat", ["sulawesi barat", "sulbar", "mamuju", "majene", "polewali", "mamasa", "pasangkayu"]),
    ("Sulawesi Selatan", ["sulawesi selatan", "sulsel", "makassar", "palopo", "parepare", "gowa", "takalar", "jeneponto", "bantaeng", "bulukumba", "sinjai", "maros", "pangkep", "pangkajene", "barru", "bone", "soppeng", "wajo", "sidenreng", "pinrang", "enrekang", "luwu", "toraja", "selayar"]),
    ("Sulawesi Tenggara", ["sulawesi tenggara", "sultra", "kendari", "baubau", "bau bau", "kolaka", "konawe", "muna", "buton", "wakatobi", "bombana"]),
    ("Gorontalo", ["gorontalo", "bone bolango", "boalemo", "pohuwato"]),
    ("Maluku Utara", ["maluku utara", "malut", "ternate", "tidore", "sofifi", "halmahera", "morotai", "taliabu"]),
    ("Maluku", ["maluku", "ambon", "tual", "masohi", "buru", "seram", "tanimbar"]),
    ("Papua Barat Daya", ["papua barat daya", "sorong", "raja ampat", "tambrauw"]),
    ("Papua Barat", ["papua barat", "manokwari", "fakfak", "kaimana", "teluk bintuni", "teluk wondama", "bintuni", "wondama", "arfak"]),
    ("Papua Selatan", ["papua selatan", "merauke", "mappi", "asmat", "boven digoel"]),
    ("Papua Tengah", ["papua tengah", "nabire", "timika", "mimika", "paniai", "deiyai", "dogiyai", "intan jaya"]),
    ("Papua Pegunungan", ["papua pegunungan", "jayawijaya", "wamena", "yalimo", "lanny jaya", "nganjuk"],),
    ("Papua", ["papua", "jayapura", "biak", "sarmi", "keerom", "waropen", "supiori", "yapen"]),
    ("Bali", ["bali", "denpasar", "badung", "tabanan", "gianyar", "klungkung", "bangli", "karangasem", "buleleng", "jembrana", "singaraja"]),
    ("Banten", ["banten", "serang", "tangerang", "cilegon", "pandeglang", "lebak", "serpong", "cisauk", "balaraja"]),
    ("Jawa Barat", ["jawa barat", "jabar", "bandung", "bogor", "bekasi", "depok", "cimahi", "sukabumi", "cianjur", "garut", "tasikmalaya", "cirebon", "indramayu", "subang", "purwakarta", "karawang", "majalengka", "sumedang", "kuningan", "ciamis", "pangandaran", "soreang", "majalaya"]),
    ("Jawa Tengah", ["jawa tengah", "jateng", "semarang", "solo", "surakarta", "magelang", "salatiga", "pekalongan", "tegal", "cilacap", "purwokerto", "banyumas", "kudus", "jepara", "pati", "rembang", "blora", "grobogan", "sragen", "karanganyar", "wonogiri", "klaten", "boyolali", "temanggung", "wonosobo", "kebumen", "purworejo", "banjarnegara", "purbalingga", "pemalang", "batang", "kendal", "demak"]),
    ("Jawa Timur", ["jawa timur", "jatim", "surabaya", "malang", "kediri", "blitar", "madiun", "mojokerto", "pasuruan", "probolinggo", "jember", "bondowoso", "situbondo", "banyuwangi", "lumajang", "sidoarjo", "gresik", "bangkalan", "sampang", "pamekasan", "sumenep", "tuban", "bojonegoro", "lamongan", "nganjuk", "ngawi", "magetan", "ponorogo", "pacitan", "trenggalek", "tulungagung", "jombang"]),
    ("Aceh", ["aceh", "nanggroe", "banda aceh", "lhokseumawe", "langsa", "sabang", "meulaboh", "takengon"]),
    ("Riau", ["riau", "pekanbaru", "dumai", "kampar", "bengkalis", "pelalawan", "siak", "rokan", "indragiri"]),
    ("Jambi", ["jambi", "kerinci", "sungai penuh", "muaro jambi", "batanghari", "tebo", "merangin", "sarolangun", "tanjung jabung"]),
    ("Bengkulu", ["bengkulu", "curup", "rejang lebong", "kaur", "seluma", "mukomuko"]),
    ("Lampung", ["lampung", "bandar lampung", "pesawaran", "pesisir barat", "tanggamus", "tulang bawang", "way kanan", "mesuji"]),
]

# Extra aliases: place names, national-park names, and typos seen in the data.
EXTRA = [
    ("Jawa Tengah", ["karimunjawa", "merbabu", "serayu", "opak", "progo", "pemali", "jratun", "jateng1"]),
    ("Jawa Barat", ["jawabarat", "gede pangrango", "halimun", "salak", "ciremai"]),
    ("Jawa Timur", ["meru betiri", "bromo", "tengger", "semeru", "bwi", "mlg", "malanv", "jawatimur"]),
    ("Banten", ["ujung kulon"]),
    ("Lampung", ["way kambas", "sekampung", "seputih"]),
    ("Kalimantan Barat", ["kubu raya", "betung kerihun", "danau sentarum", "sentarum"]),
    ("Kalimantan Tengah", ["bukit baka"]),
    ("Sulawesi Selatan", ["jeneberang", "bantimurung", "makasar"]),
    ("Sulawesi Tengah", ["lore lindu", "selawesi tengah"]),
    ("Nusa Tenggara Timur", ["kelimutu"]),
    ("Aceh", ["acev", "banda acdh"]),
    ("Sumatera Utara", ["mandailing natal", "sipirok", "kota pinang", "bukit barisan", "leuser"]),
    ("Jambi", ["berbak", "sembilang"]),
    ("Riau", ["bukit tiga puluh"]),
    ("Kepulauan Bangka Belitung", ["bangkabelitung"]),
    ("DI Yogyakarta", ["yk"]),
    ("DKI Jakarta", ["tn seribu", "kota jkt", "jkt"]),
]

GENERIC = [
    ("Unit Pusat / Kementerian", ["kementerian", "sekretariat jendral", "sekretariat jenderal", "setjen", "inspektorat", "direktorat", "bpkh", "gakkum", "bphl", "jabalnusra", "jabalnas", "pusdiklat", "rumah tangga", "biro umum"]),
    ("Pusat (nasional)", ["pusat", "pusaaat", "seluruh indonesia", "nasional", "indonesia"]),
    ("Sumatera (tidak spesifik)", ["sumatera", "sumatra"]),
    ("Jawa (tidak spesifik)", ["jawa"]),
    ("Kalimantan (tidak spesifik)", ["kalimantan"]),
    ("Sulawesi (tidak spesifik)", ["sulawesi"]),
    ("Papua (tidak spesifik)", ["papua"]),
]

UNKNOWN = "Tidak jelas"


def province_of(raw):
    text = " " + re.sub(r"[^a-z0-9 ]", " ", raw.lower()) + " "
    text = re.sub(r"\s+", " ", text)
    for name, keys in PROVINCES:
        for key in keys:
            if re.search(r"\b" + re.escape(key) + r"\b", text):
                return name
    for name, keys in EXTRA:
        for key in keys:
            if re.search(r"\b" + re.escape(key) + r"\b", text):
                return name
    for name, keys in GENERIC:
        for key in keys:
            if re.search(r"\b" + re.escape(key) + r"\b", text):
                return name
    return UNKNOWN


def canonical(values):
    """Map case-insensitive variants to the most common spelling."""
    counts = Counter(values)
    best = {}
    for value, _ in counts.most_common():
        best.setdefault(value.lower(), value)
    return {value.lower(): best[value.lower()] for value in counts}


def main():
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    ws = wb["Form Responses 1"]

    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        vals = list(row[:8])
        if all(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
            continue
        rows.append(vals)

    formasi_canon = canonical([clean(r[4]) for r in rows])
    jenjang_map = {"slta": "SLTA/Sederajat"}

    records = []
    for r in rows:
        timestamp = r[0]
        if isinstance(timestamp, datetime):
            ts = timestamp.isoformat(sep=" ", timespec="seconds")
        else:
            ts = clean(timestamp)
        formasi_raw = clean(r[4])
        jenjang = clean(r[3])
        jenjang = jenjang_map.get(jenjang.lower(), jenjang or "Tidak diisi")
        sertifikat = clean(r[6])
        sertifikat = {"iya": "Iya", "tidak": "Tidak"}.get(sertifikat.lower(), sertifikat or "Tidak diisi")
        submit = clean(r[7])
        submit = {"sudah": "Sudah", "belum": "Belum"}.get(submit.lower(), submit or "Tidak diisi")
        daerah = clean(r[5])
        records.append({
            "t": ts,
            "nama": clean(r[1]),
            "prodi": clean(r[2]),
            "jenjang": jenjang,
            "formasi": formasi_canon.get(formasi_raw.lower(), formasi_raw),
            "daerah": daerah or "Tidak diisi",
            "prov": province_of(daerah),
            "sertifikat": sertifikat,
            "submit": submit,
        })

    payload = {
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "source": SRC,
        "records": records,
    }
    with open(DST, "w", encoding="utf-8") as fh:
        fh.write("// Auto-generated by extract_data.py - do not edit by hand.\n")
        fh.write("window.FORMASI_DATA = ")
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write(";\n")

    unknown = [rec for rec in records if rec["prov"] == UNKNOWN]
    print(f"Wrote {len(records)} records to {DST}")
    print(f"Province unresolved: {len(unknown)} ({len(unknown) / len(records):.1%})")
    if unknown:
        top = Counter(rec["daerah"] for rec in unknown).most_common(15)
        for label, count in top:
            print(f"  {count:>3}  {label}")


if __name__ == "__main__":
    main()
