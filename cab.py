from functools import lru_cache

import duckdb


COMPONENTS = (
    ("identity", "Identity Gateway", True),
    ("portal", "Customer Portal", True),
    ("billing", "Billing API", True),
    ("notify", "Notification Worker", False),
    ("reports", "Reporting Service", False),
)
# Each pair points from a dependency to a consumer.
DEPENDENCIES = (
    ("identity", "portal"), ("identity", "billing"),
    ("portal", "notify"), ("billing", "reports"), ("portal", "reports"),
)
CHANGES = (
    ("CHG-101", "Rotate signing keys", "identity", 3, True, "Pending", None),
    ("CHG-102", "Deploy invoice validation", "billing", 2, False, "Pending", None),
    ("CHG-103", "Tune delivery retries", "notify", 1, True, "Pending", None),
    ("CHG-104", "Refresh reporting indexes", "reports", 1, True, "Approved", "Succeeded"),
    ("CHG-105", "Adjust session cache", "portal", 2, True, "Approved", "Rolled back"),
    ("CHG-106", "Update invoice export", "billing", 2, True, "Approved", "Succeeded"),
    ("CHG-107", "Patch delivery worker", "notify", 1, True, "Approved", "Succeeded"),
    ("CHG-108", "Replace session store", "portal", 3, False, "Deferred", None),
    ("CHG-109", "Deploy gateway policy", "identity", 2, True, "Approved", "Failed"),
)

DECISIONS = (
    ("CHG-104", "Approved", "Maintenance window confirmed"),
    ("CHG-105", "Approved", "Rollback rehearsed"),
    ("CHG-106", "Approved", "Service owner signed off"),
    ("CHG-107", "Approved", "Staged rollout agreed"),
    ("CHG-108", "Deferred", "Rollback plan required"),
    ("CHG-109", "Approved", "On-call coverage confirmed"),
)


def risk_score(likelihood, critical_services, rollback_ready):
    return likelihood + min(critical_services, 3) * 2 + (0 if rollback_ready else 2)


def recommendation(score):
    if score >= 8:
        return "Defer"
    if score >= 5:
        return "Review"
    return "Approve"


@lru_cache(maxsize=1)
def scenario():
    with duckdb.connect() as db:
        db.execute("CREATE TABLE component (id VARCHAR, name VARCHAR, critical BOOLEAN)")
        db.execute("CREATE TABLE dependency (parent VARCHAR, consumer VARCHAR)")
        db.execute("""CREATE TABLE request (
            id VARCHAR, title VARCHAR, component VARCHAR, likelihood INTEGER,
            rollback BOOLEAN, decision VARCHAR, outcome VARCHAR
        )""")
        db.executemany("INSERT INTO component VALUES (?, ?, ?)", COMPONENTS)
        db.executemany("INSERT INTO dependency VALUES (?, ?)", DEPENDENCIES)
        db.executemany("INSERT INTO request VALUES (?, ?, ?, ?, ?, ?, ?)", CHANGES)
        rows = db.execute("""
            WITH RECURSIVE affected(root, id) AS (
                SELECT id, id FROM component
                UNION
                SELECT affected.root, dependency.consumer
                FROM affected JOIN dependency ON affected.id = dependency.parent
            )
            SELECT r.id, r.title, c.name, r.likelihood, r.rollback, r.decision, r.outcome,
                   count(*) AS affected_count, count(*) FILTER (WHERE impact.critical),
                   string_agg(impact.name, ', ' ORDER BY impact.name)
            FROM request r JOIN component c ON r.component = c.id
            JOIN affected a ON r.component = a.root
            JOIN component impact ON a.id = impact.id
            GROUP BY ALL ORDER BY r.id
        """).fetchall()
    return tuple(rows)


def failure_counts(rows):
    outcomes = [row[6] for row in rows if row[6] is not None]
    failures = sum(outcome in {"Failed", "Rolled back"} for outcome in outcomes)
    return failures, len(outcomes)
