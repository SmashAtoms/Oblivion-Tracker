# Character context

* The journal provides level, race, class, birthsign, tracked quantities, active and completed quest states and recorded locations. Guild-related completions are a proxy for progress. They do not confirm rank. Recorded quantities are not proof of the equipped loadout.
* The last bound Classic import supplies saved maxima, Strength, Luck, available skill ranks, learned spell IDs and validated class roles when present. Save timestamps appear in the interface. Missing values stay unknown. A missing skill class prevents inferring the seven major skills. Other attributes and active equipment are unavailable with this schema.
* Live position is a separate observation from the shared 8767 producer. The position is not bound to the selected save. Nearby queries and trainer distance checks require fresh, valid, finite coordinates in the same exterior world. Interior positions, stale readings and incompatible worlds are declined. Current combat resources cannot be inferred from saved maxima.
* A stated level, race and build are conversation context only. The journal is unchanged. Recommendations are labeled and distinguish saved skill ranks from player goals. The assistant can suggest a summon, point to recorded sellers, compare standard training caps or explain ten major gains and sleep. It does not know all modifiers, past gains or actual combat difficulty.

The two existing sandbox profiles were queried read-only. One lacked verified class roles. Automated state-change tests use synthetic DEMO profiles in temporary directories.
