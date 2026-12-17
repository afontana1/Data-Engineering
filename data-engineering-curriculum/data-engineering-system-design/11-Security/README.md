# 11 — Data security and governance

[Course index](../README.md) · [Previous: Monitoring](../10-Monitoring/README.md) · [Next: Cost](../12-Cost-Optimization/README.md)

A data platform concentrates information that was originally distributed across many applications. This improves analytical value and creates concentrated risk. Security protects against unauthorized disclosure, modification and unavailable service; governance determines what data exists, who owns it, who is permitted to use it, how it is interpreted, and how long it should be retained. Effective design treats security as part of every data flow and lifecycle rather than a final configuration checklist.

## 1. Trust boundaries and threat modeling

Start with assets, actors, permissions, data flows and failure/abuse cases. Assets include source credentials, raw exports, intermediate datasets, catalogs, compute, backups, warehouse tables, BI exports and logs. Actors include application services, ETL workers, analysts, administrators, third-party integrations, tenants and automated jobs. For each flow ask what identity initiates it, which network and storage boundaries it crosses, and what an attacker or mistaken operator could do with its permissions.

The confidentiality-integrity-availability triad frames security goals. Confidentiality restricts access to authorized parties. Integrity prevents undetected improper modification. Availability ensures authorized users can access required systems and data. Encryption supports confidentiality but cannot stop an authorized service from overwriting a table incorrectly, or an analyst from exporting more data than needed.

```mermaid
flowchart LR
    subgraph Source["Source trust boundary"]
        DB["Operational DB"]
    end
    subgraph Platform["Restricted data platform"]
        I["Ingest workload identity"]
        RAW["Restricted raw store"]
        X["Transform workload identity"]
        C["Curated tables"]
        K["Key and secret management"]
    end
    subgraph Serving["Consumer boundary"]
        W["Governed SQL / semantic layer"]
        A["Analyst identity"]
    end
    DB -->|Read-only encrypted connection| I
    I --> RAW
    RAW --> X
    X --> C
    C --> W
    A -->|Authorized query| W
    K -.-> I
    K -.-> X
    AUD["Central audit and lineage"] -.-> I
    AUD -.-> X
    AUD -.-> W
```

The diagram separates identities and storage zones. Ingestion may read source records and write a raw prefix without being allowed to modify curated data. Transformation reads authorized inputs and writes its assigned product. Analysts query governed projections rather than raw exports. Guard administrative paths, too: a privileged person with access to the catalog, encryption keys and all object data could bypass weaker controls.

## 2. Authentication and authorization

Authentication establishes identity, whether using a human login, signed workload identity, certificate, or role assumption. Authorization determines what that identity may do to specific resources under applicable conditions. Prefer short-lived workload credentials to embedded access keys; enforce strong user authentication and controlled administrative access.

Role-based access control (RBAC) groups permissions by role: ingestion service, transformation service, finance reader, auditor. Attribute-based access control (ABAC) can add policies based on tags, dataset classification, environment or tenant. Least privilege grants the minimum permissions to accomplish the work, reducing the impact of credential compromise or operator error. Separate development, testing and production identities and restrict escalation/role assumption.

| Persona | Needs | Should not automatically get |
|---|---|---|
| Ingestion service | Read selected source, write bronze | Warehouse administration, broad source writes |
| Transformation job | Read approved datasets, publish owned targets | Unrelated raw secrets or consumer admin |
| BI analyst | Query approved views/marts | All raw PII, object-store bypass |
| Platform admin | Operate infrastructure | Unrestricted routine access to business records |
| Auditor | Read relevant audit evidence | Ability to modify audited events |

Access controls must cover each possible route. A row-filtered warehouse view provides little protection if the analyst can read underlying lake files directly. A tenant restriction in a BI UI is insufficient if API requests can bypass it. Test both allowed and denied paths, including backups, exports, service impersonation and catalog access.

## 3. Encryption, secrets and key management

Encryption at rest protects data stored on media or in object storage under the key-management and access model. Encryption in transit uses authenticated encrypted channels such as TLS to protect network communication. Encryption is not the same as access control: a service granted decrypt permission can read the underlying plaintext.

Envelope encryption typically encrypts data with a data key that is protected by a key-encryption key in a managed key service. Define key ownership, permissions, rotation, recovery and logging. Loss or unavailability of critical keys can also make legitimate data unavailable. Avoid broadly granting key decrypt permissions to identities that have no business need for the dataset.

Connection credentials, API tokens and private keys should be held in managed secret storage or avoided using workload identity. Do not commit them to Git, embed them in orchestration parameters visible in the UI, or write them into logs. Plan rotation and test the pipeline during rotation. Restrict network paths using private connectivity, approved endpoints, firewall rules and egress restrictions where appropriate. Network isolation reduces exposure but cannot replace identity-based authorization.

## 4. Data classification and minimization

Classify data according to sensitivity and allowed handling, for example public, internal, confidential, and restricted. Classification should be field- and dataset-aware: a transaction table may contain both non-sensitive category labels and restricted identifiers. A dataset derived from restricted data may remain sensitive even if obvious identifiers are removed, especially when joined with other sources or rare attributes.

Collect only data needed for defined purposes; suppress unnecessary payload fields at the appropriate boundary. Restrict raw access, use purpose-specific curated views, and enforce export controls. Masking can display part of an identifier or replace values for a consumer. Tokenization replaces a sensitive identifier with a token, potentially resolvable by an authorized token service. Hashing is one-way computation but guessable low-entropy identifiers can often be matched; hashing alone is not anonymization. Pseudonymized data may still be sensitive and linkable.

Row-level and column-level policies constrain who can see which records and attributes. For multi-tenant data, tenant ID must be part of keys and access enforcement, not an optional query filter. Keep untrusted caller-provided tenant identifiers separate from verified tenant context. Test cross-tenant denial and avoid exposing counts or metadata that reveal another tenant's activity.

## 5. Governance, catalog and lineage

A data catalog establishes discoverability: descriptions, schema, location, owner, classification and freshness. Ownership ensures someone can answer what a data product means and respond to defects. A governance process establishes approved definitions, access requests, change communication, retention and policy enforcement.

Lineage captures relationships among sources, transformation versions, input bounds, outputs and consumers. It supports impact analysis when a source field changes, investigation when a metric becomes incorrect, and tracing restricted data into derived products. Table-level lineage may be sufficient for broad dependencies; column-level and run-level lineage are important for specific critical transformations. Lineage is not useful if it is stale, incomplete or disconnected from actual published versions.

Audit records should establish who or which workload accessed or changed what resource, when, and under which authorized context. Restrict audit storage and tampering, define retention, and monitor for unusual access. Cloud API audit logs record platform actions; SQL query audit, data access logs and application events may be needed to understand actual data use. Avoid retaining raw sensitive query parameters unnecessarily.

## 6. Retention, deletion and backups

Define retention by purpose, data category, recovery requirements and applicable obligations. Immutable raw ingestion is an engineering approach, not permission to retain information forever. Deletion requests or policy changes can require updating current tables, historical snapshots, raw archives, derived products, indexes, caches, logs and exports.

```mermaid
flowchart TD
    R["Authorized retention/deletion request"] --> L["Find data through catalog and lineage"]
    L --> P["Assess applicable retention and holds"]
    P --> E["Execute approved deletion or restriction"]
    E --> D["Update current and derived products"]
    E --> S["Handle snapshots and archives under policy"]
    D --> V["Verify and record outcome"]
    S --> V
```

Logical deletes remove data from a query result but may not physically erase file bytes or historical snapshots. Table-format cleanup/expiration and object-store versioning must follow approved retention and restoration rules. Backups may have restricted restore access and scheduled expiration; a restore should not reintroduce previously deleted data into active processing. Test recovery periodically and document exceptional holds.

Systems in banking, healthcare and other regulated domains must be designed with their specific obligations in mind. Frameworks and regulations such as PCI DSS, HIPAA, GDPR or organization-specific standards differ in purpose and applicability. This guide's controls are architectural examples, not a claim of compliance or a legal interpretation. Validate requirements with the organization's qualified security, privacy and compliance owners.

## 7. Cloud realization

In AWS designs, IAM roles define workload and human permissions, key management services protect encryption keys, Secrets Manager can manage supported credentials, S3 policies restrict objects, and Lake Formation/catalog/warehouse controls can govern data access. CloudTrail and service audit/monitoring features contribute audit evidence. In Azure designs, Entra ID and managed identities, Azure RBAC, Key Vault, storage permissions, catalog/governance and SQL/compute access controls serve comparable functions.

Review the full permission evaluation model for the services you actually deploy. An overly broad role, bucket policy, shared credential, warehouse grant or key permission may undermine a narrow control elsewhere. Use infrastructure-as-code reviews, access analysis, policy tests and periodic access recertification. Do not rely on service defaults to prove compliance.

## 8. Worked example: restricted retail payment data

The analytics team needs revenue by product and region, but it does not need raw payment credentials or full customer contact information. Ingestion captures approved settlement fields with a source transaction ID, amount, currency, status and timestamp. Restricted identity mappings are stored separately with access limited to necessary services. Gold marts expose customer surrogate keys and aggregated business measures.

The design includes distinct service identities, encrypted connections/storage, controlled key usage, an authorized remediation area, audit coverage and retention policies. When a product requires a new customer attribute, review purpose and access implications before publishing it. For a suspected credential compromise, revoke or disable affected credentials, assess audit logs and data exposure, and restore authorized service safely according to the organization's incident response process.

## 9. Practice and interview reasoning

**Authentication vs authorization?** Identity tells you who a caller is; authorization decides what that verified caller can do. Encryption and network controls provide other layers.

**How would you secure multi-tenant analytics?** Verify trusted tenant context, enforce tenant-scoped access at the actual data layer, include tenant in keys and joins, isolate high-risk workloads and test cross-tenant denial paths.

**Exercise.** Draw a threat model for the retail lake. Identify at least five identities and their required read/write resources. Design policies that deny direct raw access to analysts without breaking approved marts. Trace a customer identifier through raw, silver, gold, backups and exports, then describe a governed retention/deletion and recovery test.
