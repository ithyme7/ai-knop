set -eu
cd "$(dirname "$0")"
apksigner verify AI-knop.apk
javac -cp classes -d tests tests/TestUpdates.java tests/TestReadingPuzzle.java
java -ea -cp classes:tests nl.lokaal.aiknop.TestReadingPuzzle
java -ea -cp classes:tests nl.lokaal.aiknop.TestUpdates
python tests/check_updates.py
javac -cp classes -d tests tests/Check.java tests/TestMoves.java tests/TestPlacement.java tests/TestProposal.java tests/TestTrial.java tests/LateSwipe.java tests/TestAssistant.java tests/TestPhone.java tests/TestGoal.java tests/TestLive.java
java -cp classes:tests nl.lokaal.aiknop.TestMoves
java -cp classes:tests nl.lokaal.aiknop.TestPlacement
java -cp classes:tests nl.lokaal.aiknop.TestProposal
java -cp classes:tests nl.lokaal.aiknop.TestTrial
java -cp classes:tests nl.lokaal.aiknop.LateSwipe
java -cp classes:tests nl.lokaal.aiknop.TestAssistant
java -cp classes:tests nl.lokaal.aiknop.TestPhone
java -cp classes:tests nl.lokaal.aiknop.TestGoal
java -cp classes:tests nl.lokaal.aiknop.TestLive
javac -cp classes -d tests tests/TestDock.java tests/TestStopGate.java tests/TestEdgeMotion.java
java -cp classes:tests nl.lokaal.aiknop.TestDock
java -ea -cp classes:tests nl.lokaal.aiknop.TestEdgeMotion
python tests/check_edge_ui.py
java -cp classes:tests nl.lokaal.aiknop.TestStopGate
javac -cp classes -d tests tests/TestInputPair.java
java -ea -cp classes:tests nl.lokaal.aiknop.TestInputPair
javac -cp classes -d tests tests/TestDialogSize.java
java -cp classes:tests nl.lokaal.aiknop.TestDialogSize
javac -cp classes -d tests tests/TestNotes.java
python tests/check_notes.py
python tests/check_availability.py
javac -cp classes -d tests tests/TestRecording.java
java -cp classes:tests nl.lokaal.aiknop.TestRecording
javac -cp classes -d tests tests/TestPicture.java
java -cp classes:tests nl.lokaal.aiknop.TestPicture
python tests/check_museum.py
python tests/check_inline.py
python tests/check_shell.py
python tests/check_shell_recovery.py
python tests/check_text_actions.py
python tests/check_brief.py
python tests/check_runtime.py
python tests/check_traffic.py
python tests/check_computer_use.py
python tests/check_model.py
python tests/check_wire.py
python tests/check_session.py
python tests/check_idle.py
python tests/check_goal_checks.py
python tests/check_brief_cache.py
python tests/check_preparation.py
python tests/check_text_hint_source.py
python tests/check_reply_wake.py
python tests/check_roundtrip.py
python tests/check_phone.py
python tests/check_phone_link.py
python tests/check_plan.py
python tests/check_task_runner.py
python tests/check_live.py
python tests/check_long_task.py
python tests/check_supervisor.py
python tests/check_model_plan.py
python tests/check_reliability_recovery.py
python tests/check_reliability_cross_app.py
python tests/check_reliability_evidence.py
python tests/check_reliability_preference.py
python tests/check_readout.py
python tests/check_reconnect.py
javac -cp classes -d tests tests/TestSignals.java
java -ea -cp classes:tests nl.lokaal.aiknop.TestSignals
javac -cp classes -d tests tests/TestPerception.java tests/TestRecoveryWake.java tests/TestRecoveryJourney.java
java -ea -cp classes:tests nl.lokaal.aiknop.TestPerception
java -ea -cp classes:tests nl.lokaal.aiknop.TestRecoveryWake
java -ea -cp classes:tests nl.lokaal.aiknop.TestRecoveryJourney
python tests/check_trace.py
python tests/check_completion.py
python tests/check_goal_scope.py
python tests/check_device_tools.py
python tests/check_details.py
python tests/check_scroll.py
python tests/check_pages.py
python tests/check_scan.py
python tests/check_scan_after.py
python tests/check_soak.py
python tests/check_lifecycle.py
python tests/check_crossprocess.py
python tests/check_extreme.py
python tests/check_extreme.py --choice
python tests/check_extreme.py --changed
python tests/check_extreme.py --choice --wrong
python tests/check_extreme.py --choice --wrong --ordinal
python tests/check_extreme.py --recovery
python tests/check_limits.py
python tests/check_rank.py
python tests/check_preference.py
python tests/check_return.py
python tests/check_advice.py
python tests/check_live_panel.py
python tests/check_objectives.py
python tests/check_ahead.py
python tests/check_verified.py
python tests/check_view_path.py
python tests/check_opening.py
python tests/check_search_read.py
python tests/check_draft_route.py
python tests/check_photo.py
python tests/check_live_cancel.py
python tests/check_context.py
python tests/check_targets.py
python tests/check_route.py
python tests/check_jarvis.py
python tests/check_visual_itinerary.py
python tests/check_prompt_pipe.py
python tests/check_long_input.py
python tests/check_server_stream.py
python tests/check_valid_text.py
python tests/check_speed.py
python tests/check_followup.py
python tests/check_replan.py
python tests/check_screen_changes.py
python tests/check_pointer.py
python tests/check_live_runner.py
python tests/check_live_runner.py --itinerary
python tests/check_live_runner.py --field
python tests/check_live_runner.py --keys
python tests/check_live_runner.py --draft
python tests/check_live_runner.py --detour
python tests/check_phone_popup.py
python tests/check_images.py
python tests/check_ai_key.py
python tests/check_menu_sizes.py
python tests/check_live_popup.py
python tests/check_brief_tty.py
python tests/check_expiry.py
python tests/check_settings_shortcut.py
python tests/check_sidevoice.py
python tests/check_popup.py
python tests/check_popup.py --upgrade
python tests/check_popup.py --download
python tests/check_popup.py --keyboard
python tests/check_popup.py --live
python tests/check_popup.py --warm
python tests/check_popup.py --local
python tests/check_popup.py --status
python tests/check_popup.py --existing
python tests/check_trial.py
python tests/check_installer.py
python tests/check_download.py
python tests/check_send.py
python tests/check_background.py
java -cp classes:tests nl.lokaal.aiknop.Check
python tests/check_media.py
python tests/check_taps.py
python tests/check_prompt.py
python tests/check_resume.py
python tests/video_end.py
python bench.py
