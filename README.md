# SchemaShift

**Schema drift detection & breaking change interception for data pipelines.**

Stop silent failures. When upstream sources change column names, types, or nullability, SchemaShift catches it before your ETL produces garbage data.

## The Problem

- Upstream renames `user_email` → `email` → ETL silently produces NULLs
- Column changes `INTEGER` → `VARCHAR` → dashboards show zeros for **3-7 days**
- Data teams waste 40% of time firefighting data quality issues

## 🚀 Quick Start

```bash
pip install -r requirements.txt

# 1. Snapshot your source schema
python cli.py snapshot "postgresql://user:pass@host/db" --name production

# 2. Later, snapshot again and detect drift
python cli.py snapshot "postgresql://user:pass@host/db" --name production
python cli.py diff production

# 3. Register column lineage
python cli.py lineage raw_users.email stg_users.email
python cli.py lineage stg_users.email dim_users.email_address

# 4. Check downstream impact of a change
python cli.py impact raw_users.email
```

## Core Features

- **Schema Snapshots** — Capture full schema from PostgreSQL, MySQL, SQLite, Snowflake, BigQuery
- **Breaking Change Detection** — Column removal, type changes, nullable restrictions
- **Column-Level Lineage** — Track data flow across tables and pipelines
- **Impact Analysis** — BFS traversal finds all affected downstream tables
- **CI/CD Gate** — `--fail-on-breaking` exits code 1 to block deployments

## 💰 Pricing

| Feature | Free | Pro $79/mo | Enterprise $499/mo |
|---|---|---|---|
| Schema snapshots | 3 sources | Unlimited | Unlimited |
| Drift detection | ✅ | ✅ | ✅ |
| Breaking change alerts | CLI only | + Slack/PagerDuty | + Custom webhooks |
| Column lineage | Manual | + Auto-inferred SQL | + dbt/Airflow native |
| Impact analysis | ✅ | ✅ | ✅ |
| Snapshot history | 7 days | 90 days | Unlimited + audit log |
| CI/CD integration | GitHub Actions | + GitLab/Bitbucket | + Custom pipelines |
| SSO / RBAC | — | — | ✅ |
| SLA | Community | 24h response | 4h response |

## 📊 Why Pay?

**The cost of NOT detecting schema drift:**

| Metric | Without SchemaShift | With SchemaShift |
|---|---|---|
| Time to detect drift | 3-7 days | < 1 minute |
| Cost per incident | $5,000-$50,000 | $0 (prevented) |
| Engineering hours/incident | 8-20 hours | 0 |

**SchemaShift Pro at $79/month** pays for itself after preventing **one** incident per year.
Typical data teams experience 2-4 schema drift incidents per quarter.

## Architecture

```
Data Sources → CLI snapshot → SQLite store → Diff Engine → CI gate / Alerts
                                   ↓
                           Lineage Graph → BFS Impact Analysis
```

## Supported Sources

Any SQLAlchemy-compatible database: PostgreSQL, MySQL, SQLite, Snowflake, BigQuery, Redshift, etc.

## License

BSL 1.1 — Free for teams ≤ 5 developers. Commercial license required for larger teams.
