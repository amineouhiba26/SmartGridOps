def build_incident_prompt(incident):
    """Turn an Incident's linked Alerts into a prompt asking for a plain-English summary.

    Deliberately instructs the model not to speculate about causes — its job is
    summarizing what the (non-AI) anomaly detector already flagged, not detecting
    anomalies itself. See README: "what this proves" / "what this doesn't do".
    """
    lines = [
        'You are writing a short incident summary for a human supervisor at a city '
        'infrastructure monitoring desk. Be concise: 2-4 plain-English sentences.',
        'State what was flagged, which zone(s)/sensor type(s) are involved, and the '
        "severity. Do not guess at a root cause — you're summarizing, not diagnosing.",
        '',
        f'Incident #{incident.id}, status: {incident.get_status_display()}',
        'Alerts in this incident:',
    ]
    for alert in incident.alerts.select_related('sensor', 'sensor__zone').all():
        lines.append(
            f'- {alert.get_severity_display()} severity, {alert.sensor.get_sensor_type_display()} '
            f"sensor in zone '{alert.sensor.zone.name}', z-score {alert.z_score:.1f}, "
            f'flagged at {alert.created_at:%Y-%m-%d %H:%M}'
        )
    return '\n'.join(lines)
