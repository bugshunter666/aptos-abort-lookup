# abortlookup

Decode an Aptos Move abort into the framework error it names: the constant, what it means, and where it
is defined.

An Aptos transaction that aborts reports an address, a module and a u64. The framework convention
(`move-stdlib/sources/error.move`) is `canonical(category, reason) = (category << 16) + reason`, so
`0x10006` is category 1 (`INVALID_ARGUMENT`) and reason 6, and reason 6 in `0x1::coin` is
`EINSUFFICIENT_BALANCE`. Nothing in the error tells you that. This does.

## Usage

```
python3 -m abortlookup.cli "Move abort in 0x1::coin: 0x10006"
```

```
0x1::coin: 0x10006 | category 1 (INVALID_ARGUMENT), reason 6 | EINSUFFICIENT_BALANCE - Not enough coins to complete transaction | source line 53
```

The constant form works too, and the table wins over the name in the string:

```
python3 -m abortlookup.cli "Move abort in 0x1::object::EOBJECT_NOT_FOUND(0x60002)"
0x1::object: 0x60002 | category 6 (NOT_FOUND), reason 2 | EOBJECT_DOES_NOT_EXIST - An object does not exist at this address | source line 36
```

Exit status is 0 when the code is explained, 1 when the module or code is not in the table, and 2 when
no abort can be read from the input, so it drops into a script or a CI log step.

## Where the table comes from

`data/errors.json` is generated from the framework's own Move sources, not typed by hand. Each entry
records the constant name, the doc comment above it, and its line in the source file:

```
python3 tools/extract.py --download
7 modules, 96 error constants
```

The modules covered are `aptos_account`, `aptos_coin`, `coin`, `fungible_asset`, `object`,
`resource_account` and `staking_contract`, all at `0x1`, and the category names come from
`move-stdlib/sources/error.move`. The extractor downloads those files and rebuilds the table, so the
provenance is the source itself.

## Limits

- Only the modules listed above are in the table. Anything else reports that the module is unknown
  rather than guessing.
- The canonical split only applies above `0xFFFF`; smaller codes are read as the module's own code, which
  is what the framework does.
- An abort from a non-framework module has no table to look up; the tool says so.

## Tests

```
python3 -m unittest discover -s tests
```

20 tests, no dependencies outside the standard library.

## License

MIT
