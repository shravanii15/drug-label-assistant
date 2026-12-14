# Cloud status

Last updated: 2026-12-14

## What exists
- An Azure for Students subscription is active. The portal showed $100 of credit and an
  expiry date of 2027-12-04. No payment card was needed.
- A resource group named `healthrag-rg` exists.

## What does not exist yet
- No storage account has been created. Creating one failed with `RequestDisallowedByAzure`:
  a policy on the student subscription only allows certain regions, and both East US and
  West US 2 were rejected. The list of allowed regions has not been found yet.
- No data is stored in the cloud. All data lives on the local machine.

## Next step when this is picked up again
Open Policy, then Assignments, find the "allowed resource deployment regions" assignment,
and read its allowed locations. Create the storage account in one of those regions, then
upload the 2026-12-01 snapshot and check each file against its manifest hash.

## Claims
Azure must not be claimed on a resume or in the README as used until the storage account is
created, the snapshot is uploaded and read back, and the code is on GitHub.
