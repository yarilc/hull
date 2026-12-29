# Spec Delta

## REMOVED Requirements

### Requirement: Family adopts a single reference commit
**Reason**: A family release is built from one monorepo commit, so no wrapper adopts a reference commit.
**Migration**: `family-product-release` "Release evidence identifies the tested revision".

### Requirement: Parity records distinguish adoption and runtime evidence
**Reason**: A family release is built from one monorepo commit, so no wrapper adopts a reference commit.
**Migration**: The release record separates local, published and host evidence (`release-cycles` "Release record").

### Requirement: Adoption carries required wrapper migrations
**Reason**: A family release is built from one monorepo commit, so no wrapper adopts a reference commit.
**Migration**: Release notes describe migrations (`family-product-release` "Product release metadata agrees with the family decision").
