# Contributing to QueueSense

Thank you for helping improve QueueSense! Whether you are refining embedded sensor filtering, adding new multi-lane analytics, or improving enclosures and documentation, contributions are welcome.

## Development Workflow

1. Fork the repository and create a feature branch from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. Install Python dependencies and run the test suite:
   ```bash
   pip install -r requirements-dev.txt
   python -m unittest discover -s tests -v
   ```
3. If modifying firmware (`firmware/QueueSense/QueueSense.ino`), verify compilation with PlatformIO:
   ```bash
   pio run -d firmware
   ```
4. Keep firmware constants in `firmware/QueueSense/QueueSense.ino` aligned with `backend/queuesense_hub/engine.py` (`IR_COOLDOWN_MS`, `DESK_THRESHOLD_CM`, `EWMA_ALPHA`).
5. Open a Pull Request targeting `main` with clear test results and hardware/simulation notes.
