# Shared PlatteNights guard

Run this check on two separate, inactive files before considering a new Casa Bonita bake for installation. Use a trusted pre-change copy of PlatteNights.hall and a private receipt from the build owner. The cloud studies do not establish which sections belong to Shotgun Willie's. **The live club streams remain unverified.** Never infer them from section order or from the isolated Casa and Shotgun models.

```sh
python3 -B guard.py "$ORIGINAL" "$CANDIDATE" "$PRIVATE_RECEIPT"
python3 -B test_guard.py -v
```

Use Python 3.10+ on macOS or Linux. The guard opens regular files read-only, rejects final-component symlinks and aliased inputs, checks both complete HALL layouts and compares the three approved streams byte by byte. It prints no paths or digests. Keep both HALLs and the receipt outside any public checkout. Use trusted directories and still files. Metadata checks can detect many concurrent edits but cannot lock a build.

## Private receipt

Supply one JSON object containing exactly `baseline_sha256` and `streams`. The baseline digest covers the entire approved file. A trusted build record must identify all three streams in three distinct, zero-based sections. Each entry has five fields.

| Field | Required evidence |
|---|---|
| `section` | Exact zero-based section number |
| `scope` | `whole` for a dedicated section or `slice` for confirmed shared geometry |
| `vertices` | Two integers giving byte offset and byte length **within the section's vertex block**, both multiples of 35 |
| `indices` | Two integers giving byte offset and byte length **within the index block**, both multiples of 12 for complete triangles |
| `sha256` | Lowercase SHA-256 hex for the vertex bytes immediately followed by the index bytes, without counts or padding |

Whole sections require both offsets zero and both lengths equal to their complete blocks. A slice must contain its referenced vertices. Block-relative addressing tolerates growth in an earlier Casa section without silently relocating a protected slice. Section count and protected section indices must remain stable. An older receipt using different digest conventions needs independent reconciliation before use. Do not manufacture a matching map from the candidate.

Exit 0 means the three ranges match the supplied baseline evidence and candidate. Exit 1 indicates a protected byte difference. Exit 2 means the comparison is unverified, including invalid evidence or changes in layout. Both nonzero results block release. A positive result says nothing about unselected bytes, collision or gameplay. Keep the two-venue Unreal checks and the full Casa route.

Seven temporary synthetic tests cover growth outside approved ranges, protected edits, invalid layouts, mismatched evidence, non-finite values, slice ownership and unsafe inputs. The tests have no project asset dependency.
