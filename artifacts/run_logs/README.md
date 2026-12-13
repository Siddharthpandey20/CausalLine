# Console logs and diagnostic runs

Raw console output of the long runs, kept for audit. Not results.

- `campaign.log`, `campaign.resume.log`: industry campaign 20261211T075604Z-b4537e6d (first start, then the resume).
  The matching `*.err.log` files were empty and are not kept.
- `competitor.log`: start-script output for the competitor runs (realistic 20261213T114934Z-e8cf3aca
  and stress 20261213T132852Z-7614a04b), including restarts.

Diagnostic runs under `artifacts/competitor_benchmark/` (NOT results, never quote them):
- `20261213T131017Z-4859727d`: first stress attempt with instruction-style payloads; 0/9 originals
  landed on A, so it was stopped (D-097 amendment).
- `20261213T132421Z-7614a04b`: probe with record-style payloads, IREC only, A/D/E, 1 trial; 3/3 landed.
The `-stub` runs are scripted smoke tests of the runner and are not kept.
