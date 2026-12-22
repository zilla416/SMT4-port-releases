# Copied from the SMT4-port repo (private), commit 98e6211f61c6, unchanged.
# tools/win_idle.ps1: run a program at Idle priority and return its exit code (tools/movie_convert.py low_priority).
# A Windows program started from WSL ignores nice; a child process inherits Idle from its parent. Both measured 2026-11-16
# (docs/_run/LOG.md). The one argument: a JSON file holding [program, arg, ...], so no argument is re-quoted or read as a parameter.
# NEW: no human-made example.
$a = ConvertFrom-Json (Get-Content -Raw -LiteralPath $args[0])
(Get-Process -Id $PID).PriorityClass = 'Idle'
$rest = @()
if ($a.Count -gt 1) { $rest = $a[1..($a.Count - 1)] }
try { & $a[0] @rest } catch { exit 127 }
if ($null -eq $LASTEXITCODE) { exit 127 }
exit $LASTEXITCODE
