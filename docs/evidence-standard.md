# Evidence Standard

Every durable technical conclusion should answer: what was observed, where was it observed, how was it decoded, and how was the interpretation challenged?

## Claim states

| State | Meaning |
| --- | --- |
| `hypothesis` | Proposed explanation without sufficient native confirmation |
| `observed` | Repeatable byte-, table-, property-, or object-level fact |
| `decoded` | A parser maps native data to named semantics deterministically |
| `validated` | Independent checks confirm the decode across the stated scope |
| `rejected` | Evidence disproved the claim |
| `unknown` | Explicit unresolved field or behavior |

## Minimum provenance

- claim ID and revision;
- platform and build scope;
- native package/object names;
- source file hash or inventory reference;
- byte range, export index, property path, or row identifier where applicable;
- tool and revision used;
- expected and observed result;
- limitations and counter-evidence;
- confidence independent from state.

## Transform proof

A placement claim is incomplete unless it records:

- source coordinate system and units;
- serialized local transform fields;
- attachment parent chain;
- composition order;
- pivot/origin handling;
- nonuniform and negative scale behavior;
- target coordinate conversion;
- at least one nontrivial regression case.

Visual alignment alone cannot promote a transform claim to `validated`.

## Completeness proof

Map completeness must report denominators for package coverage, actor/component discovery, asset resolution, geometry decoding, placement emission, material resolution, and intentional exclusion. Unknown denominators mean the map is not complete.

