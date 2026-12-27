"""Source-level checks for the Android shortcut editor save regression."""
import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "android/app/src/main/java/com/desklink/companion/MainActivity.java").read_text(encoding="utf-8")


class ShortcutEditorHotfixTest(unittest.TestCase):
    def test_no_framework_keyed_tag_in_save_flow(self):
        self.assertNotIn("setTag(android.R.id.", SOURCE)
        self.assertNotIn("getTag(android.R.id.", SOURCE)

    def test_pin_snapshot_propagates_through_approval(self):
        self.assertIn("final boolean pinRequested=pinAfter.isChecked();", SOURCE)
        self.assertIn("handleSave(dialog,c,response,progress,System.currentTimeMillis(),pinRequested)", SOURCE)
        self.assertIn("handleSave(dialog,c,next,progress,start,pinRequested)", SOURCE)
        self.assertIn("if(pinRequested)pins.add(id);else pins.remove(id);", SOURCE)

    def test_recover_save_button_after_sync_and_polling_errors(self):
        self.assertIn("catch(Exception e){progress.setText(Connection.error(e));dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);}", SOURCE)
        self.assertIn("progress.setTag(null);cancelApproval(c,id);progress.setText(Connection.error(e));dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);", SOURCE)
