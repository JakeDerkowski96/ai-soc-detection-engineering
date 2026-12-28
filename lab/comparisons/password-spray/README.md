# Password spray comparison cases

Third-party queries kept beside `DET-0001` to show what it does and does not
catch. They are reference material: not deployed and not validated here.

| Query | Fires on | Versus DET-0001 |
|---|---|---|
| `single-ip-many-accounts.kql` | 10+ accounts failing from one IP in 1h, any non-zero result code | No success needed, so noisier; counts more failure codes |
| `slow-and-low.kql` | A few accounts per day from one IP over several days | DET-0001 misses this: its window is one hour |
| `defender-spray-then-success.kql` | Spray then success, over `IdentityLogonEvents` | Same idea on Defender data |

Gap to decide on: a slow spray is a candidate for a second detection, with its
own golden scenario.

Sources and licences are named in each file's first line.
