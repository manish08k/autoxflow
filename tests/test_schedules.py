"""Schedule creation must reject unknown timezones before persisting a row."""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from api.routes.schedules import ScheduleCreate, create_schedule


@pytest.mark.asyncio
@pytest.mark.parametrize("timing", [{"cron_expression": "0 9 * * *"}, {"interval_seconds": 60}])
@pytest.mark.parametrize("zone", ["Unknown/City", ""])
async def test_invalid_timezone_does_not_save_or_register(mock_db, timing, zone):
    mock_db.execute.return_value = MagicMock()
    body = ScheduleCreate(workflow_id="wf", timezone=zone, **timing)

    with patch("api.routes.schedules.add_schedule") as register:
        with pytest.raises(HTTPException) as exc:
            await create_schedule(body, mock_db, SimpleNamespace(id="owner"))

    assert exc.value.status_code == 400
    assert "timezone" in exc.value.detail
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()
    register.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("options, expected", [({}, "UTC"), ({"timezone": "Asia/Tokyo"}, "Asia/Tokyo")])
async def test_valid_timezone_is_saved_and_registered(mock_db, options, expected):
    mock_db.execute.return_value = MagicMock()
    body = ScheduleCreate(workflow_id="wf", cron_expression="0 9 * * *", **options)

    with patch("api.routes.schedules.add_schedule") as register:
        result = await create_schedule(body, mock_db, SimpleNamespace(id="owner"))

    saved = mock_db.add.call_args.args[0]
    assert saved.timezone == result["timezone"] == expected
    mock_db.commit.assert_awaited_once()
    register.assert_awaited_once_with(saved)
