import pytest
from src.pipeline import run
from src.config import config
import os

def test_pipeline_partial_source_failure(monkeypatch):
    # If we disable partial sources, it should fail
    monkeypatch.setattr(config, "allow_partial_sources", False)
    
    # We can mock one of the cleaners to raise an exception
    import src.pipeline
    def bad_cleaner():
        raise ValueError("Simulated network failure")
        
    monkeypatch.setattr(src.pipeline, "clean_watsons", bad_cleaner)
    
    with pytest.raises(RuntimeError) as exc_info:
        run()
        
    assert "Mandatory source WATSONS failed" in str(exc_info.value)
    
    # Check that source_processing_status was written
    status_file = config.output_dir / "source_processing_status.csv"
    assert status_file.exists()
