# Merchant catalogs on localhost

People pages now include a Store catalog when the local almanac identifies merchant buying or selling categories, direct inventory records or spell seller data.

Store categories link to the matching Item guide chapter. Recorded inventory entries link to exact item detail dialogs. Spell sellers use the fieldbook’s seller attribution and link to exact spell detail records. A seller’s category or direct spell record is evidence of a relationship in the local data. It does not guarantee that every item is stocked at every level, time or quest state.

The audit verifies the almanac checksum, all 1,166 almanac profiles, 4,705 inventory-to-item links and 1,027 seller-to-spell links. The store panel keeps “recorded inventory” separate from category links so the UI does not turn a broad merchant category into an exact stock claim.

The local browser check covered a merchant with recorded inventory and a spell seller with exact spell links. The item and spell destinations open through the existing detail routes.
