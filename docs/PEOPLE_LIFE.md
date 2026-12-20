# People profiles on localhost

Profiles now have a boxed introduction, a Habits & character section, a daily routine and a searchable dialogue library. Service hours appear separately from personal routines. Navigation buttons move between these sections without changing the current person.

Ocheeva has individually reviewed summaries about her reading, private quarters, family and disposition. Her six timed activities agree with the installed Classic packages and UESP revision 2840102. Her additional joining package is retained under other activities and overrides.

The two A Watery Grave responses are INFO records `classic:oblivion.esm:0251CF` and `classic:oblivion.esm:0251D0`. Their recorded disposition conditions are respectively at least 30 and below 30. Selecting a topic and satisfying other quest rules can still be necessary. An INFO ID identifies a response, and its CTDA conditions restrict eligibility. This does not establish that a response fires independently of player interaction.

## Coverage and limitations

The generated guide covers 1,166 profile identities. It includes routines for 1,123, source observations for 208 and directly attributed dialogue for 870. Of 20,313 scanned INFO records, 13,879 meet the conservative attribution rule and 6,434 fall outside it. Only a mandatory subject GetIsID comparison equal to one establishes attribution. OR groups, target checks, generic faction or race dialogue and indirect script attribution are excluded.

The timeline preserves package priority, calendar constraints, record IDs and conditions. Recorded places link to local city/place pages; room-level entries fall back to the person's mapped home or workplace when the room itself has no dedicated page. It shows possible activities. It does not evaluate live game state, package flags or script overrides. Uninterpreted conditions retain their original bytes. Dialogue availability can also depend on quest-level rules, topic selection, prior responses and scripts.

Other profiles use selected UESP observations with revision links and CC BY-SA 2.5 attribution. They have not all received the individual editorial review applied to Ocheeva. Locations reflect package destinations or documented observations. They do not establish a psychological interpretation of room contents.

## Validation

The build checks the pinned UESP archive, installed plugin hashes, catalog manifest and People index. Each generated profile and underlying record has a checksum. Profiles are loaded separately and checked against their content-addressed filenames. The paired HTTP page reads profiles through the authenticated `/api/v1/reference/personality/{filename}` endpoint, which verifies the SHA-256 filename before returning the file. This keeps daily routines available on the second PC where browser Web Crypto is unavailable.

The audit repeats the existing story checks for 1,166 people and 405 place notes. It rechecks all 1,166 new profile files, 1,143 original portraits and 545 Prima page hashes. The private report is written to `.local/people-life-audit.json`. Checksums establish integrity and consistency. They do not establish complete factual or behavioral coverage.

The decoder follows the [xEdit TES4 record definitions](https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.6/Core/wbDefinitionsTES4.pas) and [shared schedule definitions](https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.6/Core/wbDefinitionsCommon.pas). The [Construction Set dialogue filtering documentation](https://cs.uesp.net/wiki/Filtered_Dialogue) explains why speaker attribution requires conditions.

## Rebuilding the private guide

Set `ATLAS_DATA` to the sandbox and `PYTHONPATH` to `backend;.`. Run the following from the development checkout, passing the path to the pinned private archive.

```powershell
.\.venv\Scripts\python.exe -m tools.build_personality $archive
.\.venv\Scripts\python.exe -m tools.audit_personality $archive
```

Generated files stay under the ignored `frontend/public/atlas-personality` directory. The build reads game files without changing or executing them. Refresh the page after rebuilding guide data.
