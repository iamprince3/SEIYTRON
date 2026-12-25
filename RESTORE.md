# Restore guide and verified file identity

## 1. Obtain the public source

```powershell
git clone https://github.com/iamprince3/SEIYTRON.git
Set-Location SEIYTRON
```

The public release has 51 final native Structured Text exports, matching the retained local source files byte-for-byte. All tracked file integrity information is recorded in [PUBLICATION_MANIFEST.json](PUBLICATION_MANIFEST.json). The old STAGE_MANIFEST.json documents the prior staging snapshot, not later documentation changes.

To rebuild the text-level program for study, use the declaration/implementation pairs and object names in [source_manifest.json](Industrial_HMI_V3_Accuracy/Source_Code_Production_Final/source_manifest.json). In CODESYS V3.5 SP22 Patch 5, create the virtual device and application; recreate the DUTs, GVLS, FBs, program declarations and implementations as listed. The text exports alone do not reconstruct the native Ladder permissive implementation, visualization geometry, alarm/trace objects, task setup or device metadata exactly. Do not claim an exact native reconstruction from the exports.

## 2. Exact owner recovery (not included in public source)

A separately retained **access-restricted** GitHub restore ZIP was independently downloaded and CRC-checked during the 25 December 2026 repository audit. It includes the exact final native CODESYS project and does not expose the private repository here. The owner of this repository can retrieve the authorized restore copy.

| Verified file | Bytes | SHA-256 |
|---|---:|---|
| SEIYTRON_Private_Clean_Restore.zip | 5,397,074 | `4c7df274b80b254b34f6844ef47c97118f0d6c335910eda3eaaeeb14ce399216` |
| SEIYTRON_Industrial_HMI_V3_Production_Final.project | 968,016 | `c6538091a267e68a86c2f716af3166869a01c6c79f6a63bfa458ec4e0f4cce82` |

The archive contains 194 entries; CRC passed. The native member is at `SEIYTRON/Industrial_HMI_V3_Accuracy/SEIYTRON_Industrial_HMI_V3_Production_Final.project` and matches the retained verified local native SHA-256. The native binary remains restricted: static strings can be screened, but its opaque metadata and vendor-material redistribution rights cannot be completely established.

Extract into a fresh, separate directory (not over an existing active project). In PowerShell, use `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` to verify both downloaded ZIP and extracted native member. Review the included restore instructions and source dependencies. Use a properly installed CODESYS V3.5 SP22 Patch 5 and the CODESYS simulator, offline only. Use the documented expected paths or carefully update local launcher path settings in your restored working copy. The launcher expects a local Python environment and loopback-only web service. The public guide is [HARDENED_GUIDE.md](Industrial_HMI_V3_Accuracy/HARDENED_GUIDE.md).

To compile, open the native file and build the application. Verify the CODESYS target is the built-in simulator and not real equipment before logging in/running. Do not overwrite original sources, bypass simulator safety controls, or connect to physical equipment. Open the browser interface only on the local host after the native RUN status and fresh historian signals agree.

## 3. What was and was not tested during this audit

The public source and exact native backup identities were verified from bytes and the remote ZIP. This audit did not run the PLC, launch the bridge, or recompile on a fresh CODESYS install. Previously recorded validation is linked in [README.md](README.md) and is not claimed as a new runtime result. Native project binary is not included in the source-only public clone.
