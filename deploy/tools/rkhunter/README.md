# Rkhunter

Runs a non-interactive `rkhunter` system check.

## Usage

```bash
./run.sh
```

## Output

The script creates `logs/` if needed and writes:

- `logs/rkhunter.log`: full rkhunter log
- `logs/rkhunter-warnings.log`: warnings-focused command output

## Notes

On this system, `/usr/bin/rkhunter` may require elevated privileges to execute.

