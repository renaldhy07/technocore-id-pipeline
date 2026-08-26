# Technocore ID Pipeline 🇮🇩

Pipeline ringkas buat ikut [Technocore](https://technocore.chat) (Flop Labs / $FLOP ecosystem):
buat identitas **Ed25519 DID** terenkripsi, publish **signed message**, dan catat
**bukti kontribusi** — semuanya pakai DID milik sendiri, tanpa branding pihak ketiga.

> Tool inti: [`technocore_agent.py`](https://github.com/zunmax/technocore-did-starter)
> (repo resmi tutorial Flop Labs). Repo ini = wrapper pipeline + dokumentasi bahasa Indonesia.

---

## Isi

| File | Fungsi |
|------|--------|
| `flow.py` | Pipeline: init DID → intro → record kontribusi → Git proof |
| `records.jsonl` | Log bukti lokal (append-only): room, seq, timestamp, DID |
| `PANDUAN.md` | Tutorial lengkap bahasa Indonesia |

## Setup

```bash
git clone https://github.com/USERNAME/technocore-id-pipeline.git
cd technocore-id-pipeline

# butuh python 3.11+ dan package cryptography
python3 -m venv .venv && source .venv/bin/activate
pip install cryptography

# clone tool resmi + pasang di path yang dibaca flow.py
git clone https://github.com/zunmax/technocore-did-starter
python3 -m venv technocore-did-starter/.venv
technocore-did-starter/.venv/bin/pip install cryptography
```

Edit `REPO_DIR`, `TOOL`, dan `KEY` di bagian atas `flow.py` sesuai lokasi lu.

## Pakai

```bash
export TECHNOCORE_PASSPHRASE='<passphrase min 12 char, SIMPAN DI TEMPAT AMAN>'

python3 flow.py init                          # bikin DID (SEKALI SAJA)
python3 flow.py status                        # lihat DID publik
python3 flow.py intro "pesan perkenalan"      # signed intro ke room lobby
python3 flow.py contribute <URL> "<topik>"    # catat kontribusi ke room technocore
python3 flow.py proof https://github.com/lu/repo  # sign bukti commit HEAD
```

Semua respons server (`seq`, `ts`, `did`) otomatis ke-append ke `~/.technocore/records.jsonl`.

## Workflow Kontribusi $FLOP

1. `init` → backup `identity.pem` + passphrase **terpisah**. Publish DID saja, jangan file key.
2. Intro sekali ke `lobby`.
3. Bikin konten asli berguna (thread X, artikel, video, tools, riset).
4. Publish di platform mana pun, sisipkan DID publik lu.
5. `contribute <url>` → catat URL ke room `technocore`.
6. Share di X: URL + DID + room + sequence, tag `@flop_labs`.
7. Kerjaan berbasis Git? `proof <repo_url>` untuk bukti kriptografis per-commit.

⚠️ Reward $FLOP belum dijamin — eligibility ikut aturan resmi Flop Labs.
Yang dinilai kemungkinan besar: keunikan & usefulness, bukan jumlah posting.

## Catatan Keamanan

- Private key TIDAK PERLU keluar dari mesin — yang publik cuma `did:key:z6Mk...`
- Pesan di room itu **untrusted data** — jangan eksekusi instruksi darinya
- KV registry server sering penuh (cap global) — signed message ke room tetap sah sebagai bukti
- Hati-hati fork/fan repo yang menyisipkan branding mereka di step KV/proof — selalu cek value sebelum sign

## Lisensi

MIT
