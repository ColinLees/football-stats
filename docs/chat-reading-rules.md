# Chat reading rules

Rules for turning the WhatsApp chat into match data. Use them when you add a match by hand from the chat.
The chat file is `private/2026-whatsapp-chat.md`. It is private and never committed. The phone number map is also private (`private/phone-number-map.md`).

The chat is markdown: `## <date>` headings, then `[HH:MM] **Sender:** text` lines (see `tools/chat/parse_chat.py`). Senders without a saved contact appear as phone numbers. The map of numbers to names is in the private folder.

**Player names**
- "Alex" / "Alex of old" / "Old Alex" = **Alex W**. "New Alex" / "Alex new" / "Alex p" = **Alex P**. Alex P first appears on 3 Feb as a guest brought by Jon G ("Jon g Alex"), and the 3 Feb sheet's "Jon g James" means James, another guest.
- "Matt old" = **Matt**. **Matt new** (one game, 1 Sep) is a different person and is kept separate. The owner confirmed he was removed from the table.
- Spelling variants: "Sharav" = Shrav, "Col" = Colin, "Jonc" = Jon C, "Paul Garratt" = Paul G, "Tommy" = Tom W (context-dependent).
- Canonical names used in the JSON: Tony, Carl, Mitch, Joe, Shrav, Ian, Jon C, Colin, Tom W, Jon G, Alex W, Paul B, Duncan, Sam, Alex P, James, Chris, Matt, Matt new, Ste, Aaron, Kieran, Tom H, Paul G, Mark.

**Substitutions.** The final teams come from the last team sheet, then any change Tony confirmed that day. Cases worth knowing about (all also in `notes`):
- 3 Feb: 6 v 5 until Matt joined to make 6 v 6.
- 31 Mar: Tom W dropped out, Ian replaced him on Colours, and Tony swapped Matt (now Whites) and Mitch (now Colours).
- 7 Apr: Joe dropped out, Ian came in, and a fully revised sheet was posted that day.
- 5 May: Alex W and Joe dropped out, giving 6 v 5.
- 7 Jul: Mitch dropped out and Alex P replaced him (revised sheet that morning).
- 21 Jul: three sheets were posted; the last one (12:04) is the final.
- 8 Sep: Ste replaced Aaron, who couldn't get there until about 17:30.
- 27 Oct: Mark replaced Paul B on Colours.
- 1 Dec: moved to 6 v 7 after drop-outs and a switch of Alex W and Aaron.
- 8 Dec: sheet was 5 v 5; Tony and Mark were added on the day (Tony Whites, Mark Colours).
