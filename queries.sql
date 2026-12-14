-- Headline queries (run against final_incidents: one row per incident,
-- built from the event log in analysis.py)

-- 1) Overall SLA attainment
SELECT COUNT(*) AS incidents,
       ROUND(100.0 * SUM(made_sla = 'true') / COUNT(*), 1) AS pct_met_sla
FROM final_incidents;

-- 2) SLA attainment by priority — the headline finding
SELECT priority, COUNT(*) AS incidents,
       ROUND(100.0 * SUM(made_sla = 'true') / COUNT(*), 1) AS pct_met_sla
FROM final_incidents
GROUP BY priority
ORDER BY priority;

-- 3) Resolution hours by priority (median computed in Python; mean shown here)
SELECT priority, COUNT(*) AS resolved,
       ROUND(AVG((julianday(resolved_at) - julianday(opened_at)) * 24), 1)
           AS mean_resolution_hours
FROM final_incidents
WHERE resolved_at IS NOT NULL
GROUP BY priority
ORDER BY priority;

-- 4) Largest categories and their SLA attainment
SELECT category, COUNT(*) AS incidents,
       ROUND(100.0 * SUM(made_sla = 'true') / COUNT(*), 1) AS pct_met_sla
FROM final_incidents
GROUP BY category
ORDER BY incidents DESC
LIMIT 8;

-- 5) Reassignment and reopen burden
SELECT ROUND(AVG(CAST(reassignment_count AS INTEGER)), 2) AS avg_reassignments,
       MAX(CAST(reassignment_count AS INTEGER)) AS max_reassignments,
       SUM(CAST(reopen_count AS INTEGER) > 0) AS incidents_reopened
FROM final_incidents;

-- 6) Data-quality checks
SELECT COUNT(*) AS closed_without_resolved_at
FROM final_incidents WHERE resolved_at IS NULL;

SELECT COUNT(*) AS events_missing_assignment_group
FROM event_log WHERE assignment_group IS NULL;

SELECT COUNT(*) AS events_invalid_state
FROM event_log WHERE incident_state = '-100';
