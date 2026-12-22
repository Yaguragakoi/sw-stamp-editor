cd /home/claude/road
python3 local.py 2>/dev/null | grep -E "×|計"; python3 prof.py 2>/dev/null | grep -E "ループ|本線トンネル" | tail -2; python3 cut.py 2>/dev/null | grep -cE "三角形"; python3 mesh.py 2>/dev/null | tail -2
