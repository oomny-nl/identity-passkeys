# What if a caseworker loses a device?

[Back to the lab](../README.md) · [Recording · 64 s](identity-passkeys.en.mp4)

Lindevoort   /   Local run · synthetic case · paced replay

| Step | Event | Result | Detail |
| --- | --- | --- | --- |
| 1 | First passkey verified. | ALLOW | `caseworker-7 / sign_in / case-portal / verified_device` |
| 2 | Second device ready. | ALLOW | `caseworker-7 / backup / case-portal / verified_device` |
| 3 | Removed device refused. | DENY | `caseworker-7 / lost / case-portal / verified_device` |
| 4 | The removed device cannot authorize a replacement. | DENY | `caseworker-7 / recover / case-portal / verified_device` |
| 5 | The spare passkey authorizes registration. | ALLOW | `caseworker-7 / recover / case-portal / verified_device` |
| 6 | Fresh verification for administration. | ALLOW | `caseworker-7 / step_up / case-portal / verified_device` |
