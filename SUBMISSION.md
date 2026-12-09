# SUBMISSION — WeightLens (2026 Bittensor Global Hackathon, Track 2)

- **Kontes:** 2026 Bittensor Global Hackathon (Federation, di HackQuest)
- **URL resmi:** https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon?tab=projectGallery
- **Pool total:** US$17.000 — Track 2 Developer Tools & Infrastructure: US$3.000
  (1st US$1.500, 2nd US$1.000, 5× community prize US$100 via voting platform)
- **Deadline:** 12 Januari 2027, 23:59 UTC+8 = **22:59 WIB** (roster lock)
- **Peserta:** 262+ terdaftar (halaman resmi, dibaca 8–9 Des 2026; sumber
  lain 267–289) untuk 3 track sekaligus — jauh dari massal ribuan.
- **Eligibility:** worldwide 18+, subject to local laws/sanctions → Indonesia
  eligible (tidak ada pengecualian Indonesia). Tim 1–5, satu proyek per peserta.
- **AI:** halaman resmi menyediakan "Prepare with AI — Use this prompt in your
  AI IDE"; tidak ada larangan AI. Disclosure AI ada di README & teks submit.
- **Tanpa interview/presentasi/Q&A live:** deliverable hanya deskripsi, repo
  GitHub open-source, prototipe jalan, video demo, pitch tertulis. Tidak ada
  sesi live di aturan yang dibaca.
- **Biaya:** nol. Payout USDC on-chain ≤30 hari setelah pengumuman, dengan
  KYC/sanctions check standar (langkah Rama bila menang).

## Teks siap tempel ke form HackQuest

**Project name:** WeightLens — Bittensor Incentive & Validator-Weight Auditor

**Track:** Developer Tools & Infrastructure

**Description (EN):**
WeightLens is an offline auditor that tells subnet owners and validators
whether incentive is flowing to the best miners — or being gamed. From a
metagraph snapshot you export yourself (no wallet, no keys, no network), it
detects near-identical validator weight vectors (possible weight-copying),
correlated validator clusters and their joint stake share, self-weighting,
inactive high-stake validators, incentive concentration (Gini/HHI/top-5),
and incentive-vs-support divergence. Every finding is explained in plain
English with evidence numbers, and the 0–100 risk score is a transparent sum
of severities — flags are review signals, not accusations. Python 3 standard
library only, 18 automated tests, JSON + self-contained HTML reports, and a
clearly-labelled synthetic demo that plants one copycat pair, one
self-weighting validator, and one inactive validator so judges can see every
flag in 30 seconds.

**AI disclosure:** Built with AI assistance (code/tests/docs drafted with an
AI coding assistant, reviewed and executed locally; 18/18 tests pass).

**Repo:** (isi setelah Rama membuat repo publik — lihat RAMA_STEPS.md)
**Demo video:** (isi setelah upload — skrip di RAMA_STEPS.md)

## Pitch tertulis (go-to-market, ringkas)

- **Users:** subnet owners (protect incentive integrity), validators (prove
  independence), delegators (check where stake-weighted votes go).
- **Wedge:** free open-source CLI + shareable HTML report; zero setup is the
  adoption hook in a ecosystem where most tooling needs chain access/keys.
- **Monetization later:** hosted multi-tempo monitoring + alerts per subnet;
  audit reports for new subnet launches.
- **Roadmap:** subtensor export helper → multi-tempo diffing → alert webhook.

## Bukti kerja lokal

- `python3 -m unittest discover -s tests` → 18/18 OK
- `python3 -m weightlens.cli demo` → risk 60/100, 3 findings persis yang
  ditanam (self-weighting, inactive, near-identical 7↔8 cosine 1.000)
- Contoh output: `examples/demo-report.json`, `examples/demo-report.html`
