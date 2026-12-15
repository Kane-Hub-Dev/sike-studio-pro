"""Static checks only: these do not enable or execute production schedules."""
from pathlib import Path


def test_external_workflows_remain_opt_in_and_use_expected_commands():
    root=Path('.github/workflows')
    cases=[('daily-reminder.yml','SIKE_DAILY_REMINDER_ENABLED','daily-reminder'),
           ('item-reminders.yml','SIKE_ITEM_REMINDERS_ENABLED','item-reminders'),
           ('upload-retry.yml','SIKE_UPLOAD_RETRY_ENABLED','upload-retry')]
    for name,flag,command in cases:
        source=(root/name).read_text()
        assert "vars."+flag+" == 'true'" in source
        assert 'python manage.py '+command in source
        assert 'SIKE_SCHEDULE_DATABASE_URL' in source and 'SIKE_SCHEDULE_RESEND_API_KEY' in source and 'SIKE_SCHEDULE_RESEND_FROM' in source
        assert "MAIL_BACKEND: 'resend'" in source
    daily=(root/'daily-reminder.yml').read_text()
    assert "'0 4 * * *'" in daily and "'15 4 * * *'" in daily
    assert 'SIKE_REMINDER_OWNER_EMAIL' in daily
