set dotenv-load

# List recipes
default:
    @just --list

# Install deps and the pre-commit hook
setup:
    uv sync --all-packages
    uv run prek install

# Run all pre-commit checks (lint, format, types, hygiene)
check:
    uv run prek run --all-files

# Run the test suite
test *args:
    uv run pytest {{args}}

# Format and autofix
fmt:
    uv run ruff check --fix
    uv run ruff format
    -uv run prek run prettier --all-files

# Upload the latest TrainerDay ride to Garmin Connect (real account!)
trainerday:
    uv run trainerday

# Analyze today in a background Claude session
[working-directory: 'coach']
analyze:
    claude --bg --name "$(date +%F) analysis" "/analyze-day"

# Upload the latest TrainerDay ride, then analyze today (real account!)
ride: trainerday analyze

# Download an album from YouTube Music into music/
[positional-arguments]
album *query:
    uv run album "$@"

# Copy albums to a Shokz device in track order
shokz:
    uv run shokz
