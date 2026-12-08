import importlib
from unittest import mock

import pandas as pd
import pytest


module = importlib.import_module("02_AI.Dataset.history_downloader")

downloader = module.downloader
HistoryDownloader = module.HistoryDownloader


def _sample_ohlc_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.date_range("2026-01-01", periods=5, freq="5min", tz="UTC"),
            "open": [4300.0, 4301.0, 4302.0, 4303.0, 4304.0],
            "high": [4301.0, 4302.0, 4303.0, 4304.0, 4305.0],
            "low": [4299.0, 4300.0, 4301.0, 4302.0, 4303.0],
            "close": [4300.5, 4301.5, 4302.5, 4303.5, 4304.5],
            "tick_volume": [100, 110, 120, 130, 140],
            "spread": [20, 20, 20, 20, 20],
            "real_volume": [0, 0, 0, 0, 0],
        }
    )


@pytest.mark.offline
def test_history_mocked(tmp_path):
    sample_df = _sample_ohlc_frame()
    fake_fetcher = mock.MagicMock()
    fake_fetcher.last_resolved_symbol = "XAUUSDm"
    fake_fetcher.fetch.return_value = sample_df

    test_downloader = HistoryDownloader(output_directory=tmp_path)
    with mock.patch.object(module, "fetcher", fake_fetcher):
        files = test_downloader.download(bars=500)

    assert len(files) == 7
    assert fake_fetcher.fetch.call_count == 7
    assert all(path.is_file() for path in files)
    assert all(tmp_path.resolve() in path.resolve().parents for path in files)
    assert len(test_downloader.last_exports) == 7
    assert all(item["bars"] == len(sample_df) for item in test_downloader.last_exports)


@pytest.mark.mt5
def test_history_integration():
    files = downloader.download(bars=500)

    assert len(files) == 7
