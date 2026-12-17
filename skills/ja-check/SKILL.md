---
name: ja-check
description: Find and add Japanese translations missing from ja.json.
  Use when the user asks to translate the app into Japanese or check Japanese translations.
---
1. Run `python .claude/skills/ja-check/scripts/check.py .`
2. Tell the user how many keys are missing.
3. Add each missing key to messages/ja.json with a natural Japanese translation.
   Use です/ます for messages. Use short nouns for buttons (購入, not 購入する).
4. Run the script again and confirm missing_count is 0.