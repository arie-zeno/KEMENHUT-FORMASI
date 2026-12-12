# AGENTS.md

## What this is
A build-free static dashboard plus the source spreadsheet of Indonesian civil-service formation selection responses.

- `formasi.xlsx` — source data (1,171 non-blank responses).
- `extract_data.py` — converts the spreadsheet to `data.js` (normalizes labels, approximates province).
- `index.html`, `styles.css`, `app.js` — the site ("Peta Saingan Formasi"). Open `index.html` directly; no server or build step. `data.js` is loaded via `<script>` so `file://` works.

## Regenerate data
- `python3 extract_data.py` — reads `formasi.xlsx`, writes `data.js`. Do not hand-edit `data.js`.
- Optional args: `python3 extract_data.py <input.xlsx> <output.js>`.
- Requires `openpyxl` (3.1.5 installed). No build/test/lint/typecheck.

## Reading the spreadsheet
- Use Python with `openpyxl` or the `xlsx` zip/XML directly.
- One sheet: `Form Responses 1`. Excel table/defined name: `Form_Responses`.
- Only columns A–H are meaningful; I–N are always empty. Headers:
  `Timestamp`, `Nama (inisial/samaran)`, `Prodi/Jurusan`, `Jenjang pendidikan`, `Formasi yang dipilih`, `Pilihan daerah penempatan (kab/kota - provinsi)`, `Mempunyai sertifikat sesuai formasi yang dilamar`, `SUBMIT`.

## Gotchas (verified)
- `ws.max_row` is **2272**, but real data ends at **row 1173** (1,099 trailing blank rows). There is also at least one internal fully-blank row. Filter out blank rows rather than trusting row counts.
- Non-blank records: **1,171**. The `Form_Responses` table ref (`A1:H1173`) includes the header and a blank row.
- Values are dirty free text; normalize before grouping/counting:
  - `Jenjang pendidikan`: `SLTA` vs `SLTA/Sederajat`; also `Lainnya`, `D-III`, `D-IV`, `S1`.
  - `SUBMIT`: `Belum`, `Sudah`, plus lowercase `belum`.
  - Case variants also exist for formasi (`polisi kehutanan pemula`) and certificate (`tidak`); `extract_data.py` canonicalizes them to the most common spelling.
  - Region (`Pilihan daerah penempatan`) is inconsistent: abbreviations (`Jabar`, `jateng`, `Ntb`), local spellings, `kab.sukabumi jawa barat`, `Tidak tau`, etc. There are ~603 distinct raw values.
- The `prov` field in `data.js` is a **heuristic** province guess from free text (~98% resolved; rest `Tidak jelas`). Do not treat it as authoritative; `daerah` keeps the raw input.
- Data is in Indonesian; keep formasi/region labels as-is unless the task asks to normalize.

## Conventions
- Do not modify the `.xlsx` in place; write results to a new file or report.
- No version control in this directory.
