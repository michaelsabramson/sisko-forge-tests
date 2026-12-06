# Compliance notes (agreed 2026-12-06)

Not legal advice. These are the safeguards we keep so Deck Lab stays within Wizards' Fan Content Policy as far as we
can tell, and stays a good citizen of the data sources and software it uses. Re-check them before any public launch,
and before adding paid capacity. If this becomes a business: an hour with an IP lawyer, and ask Wizards for written
permission (the policy names game mechanics, which a rules engine is, as needing it).

## Wizards of the Coast (Fan Content Policy)
- Every feature, including running simulations, is free to use and access. Payment, if ever added, only buys speed and
  capacity (priority, more runs per day), never a feature, a result or access. A free tier must be genuinely usable.
- Every page shows the policy's notice: "Deck Lab is unofficial Fan Content permitted under the Fan Content Policy.
  Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of
  the Coast LLC." (docs/index.html footer).
- No Wizards logos, mana or set symbols, and no "Magic", "MTG" or "Magic: The Gathering" in the product's name or
  branding. Card names in content are fine. The site logo is a plain generic shape.
- Nothing that looks like or works as a proxy maker: no printable or full-resolution card renders of our own, no
  custom card frames.

## Scryfall (card data and images)
- Card images and art only come from Scryfall's API, shown as Scryfall serves them (no edits to card images).
- Art crops always credit the artist (deck tiles show "Art: <artist>"). Credit Scryfall in the footer.
- Never put Scryfall data or images behind a paywall.

## Forge (GPL-3.0)
- Our engine changes are public: forge.patch and forge.cards.patch in this public repository. Keep the repository
  public, keep the patches under GPL-3.0, and link Forge in the footer. If the engine is ever distributed separately
  (e.g. a desktop runner), ship it with source and the GPL licence.

## EDHREC
- No terms of use found online (2026-12-06). Before relying on EDHREC data in anything commercial (e.g. priors built
  from EDHREC average decks), ask EDHREC for permission, or build from public decklists under the source sites' API
  terms instead.

## GitHub Actions
- GitHub's terms allow Actions only "to develop and test your application(s)". Our own testing is fine; simulations
  run for other users must run on our own hardware, never on Actions.
