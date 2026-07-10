python run_pipeline.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "Pipeline failed!"
    exit $LASTEXITCODE
}

python validate_output.py output/latest
if ($LASTEXITCODE -ne 0) {
    Write-Host "Validation failed!"
    exit $LASTEXITCODE
}

python idempotency_check.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "Idempotency check failed!"
    exit $LASTEXITCODE
}

python -m pytest tests/test_final_adversarial_mutations.py -v
if ($LASTEXITCODE -ne 0) {
    Write-Host "Mutation tests failed!"
    exit $LASTEXITCODE
}

Write-Host "All steps completed successfully!"
