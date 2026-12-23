import tempfile
import unittest
from pathlib import Path
from ordenix import build_plan, move_without_overwrite, undo_move, category, GROUPS

CATEGORIES = set(GROUPS) | {"Otros"}


class TestOrganization(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name).resolve()

    def tearDown(self):
        self.temp.cleanup()

    def put(self, name, data=b"data"):
        file = self.folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        return file

    def test_classify_and_undo(self):
        source = self.put("Foto.JPG", b"unchanged")
        self.put("notas.pdf")
        self.put(".oculto")
        self.put("Sub/other.txt")
        plan, errors, ignored = build_plan(self.folder, CATEGORIES)
        self.assertFalse(errors)
        self.assertEqual(2, len(plan))
        self.assertEqual(2, ignored)
        item = next(m for m in plan if m.source == source)
        self.assertEqual("Imágenes", item.destination.parent.name)
        move_without_overwrite(item.source, item.destination, item.signature)
        self.assertFalse(source.exists())
        self.assertEqual(item.destination.read_bytes(), b"unchanged")
        undo_move(item)
        self.assertEqual(source.read_bytes(), b"unchanged")

    def test_conflict_renamed_and_no_overwrite(self):
        source = self.put("notas.pdf", b"new")
        self.put("Documentos/notas.pdf", b"old")
        plan, _, _ = build_plan(self.folder, CATEGORIES)
        item = plan[0]
        self.assertEqual("notas (2).pdf", item.destination.name)
        item.destination.write_bytes(b"later")
        with self.assertRaises(FileExistsError):
            move_without_overwrite(item.source, item.destination, item.signature)
        self.assertEqual(source.read_bytes(), b"new")
        self.assertEqual(item.destination.read_bytes(), b"later")

    def test_changed_after_scan(self):
        source = self.put("audio.mp3")
        item = build_plan(self.folder, CATEGORIES)[0][0]
        source.write_bytes(b"different size")
        with self.assertRaises(ValueError):
            move_without_overwrite(item.source, item.destination, item.signature)
        self.assertTrue(source.exists())

    def test_undo_conflict(self):
        source = self.put("test.txt")
        item = build_plan(self.folder, CATEGORIES)[0][0]
        move_without_overwrite(item.source, item.destination, item.signature)
        source.write_bytes(b"replacement")
        with self.assertRaises(FileExistsError):
            undo_move(item)
        self.assertTrue(item.destination.exists())
        self.assertEqual(source.read_bytes(), b"replacement")

    def test_category_filter(self):
        self.put("task.py")
        self.put("sample.xyz")
        plan, _, _ = build_plan(self.folder, {"Código"})
        self.assertEqual(1, len(plan))
        self.assertEqual("task.py", plan[0].source.name)
        self.assertEqual("Otros", category(Path("unknown.foo")))



import os
import time
from ordenix import inspect_folder, archive_plan, remove_file, guard


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.path = self.folder / "foto.jpg"
        self.path.write_bytes(b"test")
        old = time.time() - 200 * 86400
        os.utime(self.path, (old, old))
        self.item = inspect_folder(self.folder, 180)[0][0]

    def test_old(self):
        self.assertEqual(self.item.note, "Antiguo")
        self.assertFalse(inspect_folder(self.folder, 365)[0][0].note)

    def test_archive(self):
        m = archive_plan([self.item], self.folder)[0]
        self.assertTrue(m.destination.parent.name.startswith("Antiguos "))
        move_without_overwrite(m.source, m.destination, m.signature)
        undo_move(m)
        self.assertEqual(self.path.read_bytes(), b"test")

    def test_delete(self):
        with self.assertRaises(ValueError):
            remove_file(self.item, self.folder, "no")
        self.assertTrue(self.path.exists())
        remove_file(self.item, self.folder, "ELIMINAR")
        self.assertFalse(self.path.exists())

    def test_changed(self):
        self.path.write_bytes(b"new content")
        with self.assertRaises(ValueError):
            remove_file(self.item, self.folder, "ELIMINAR")
        self.assertTrue(self.path.exists())

    def test_temp(self):
        tmp = self.folder / "test.part"
        tmp.touch()
        self.assertEqual(len(build_plan(self.folder,CATEGORIES)[0]), 1)
        os.utime(tmp, (time.time()-864000,)*2)
        self.assertIn("Temporal o incompleto",[r.note for r in inspect_folder(self.folder,180)[0]])

    def test_directory(self):
        (self.folder / "keep").mkdir()
        item = next(r for r in inspect_folder(self.folder,180)[0] if not r.sig)
        with self.assertRaises(ValueError):
            remove_file(item, self.folder, "ELIMINAR")

    def test_protected(self):
        with self.assertRaises(ValueError):
            guard(Path.home().resolve())

    def test_link(self):
        try:
            (self.folder / "Imágenes").symlink_to(self.folder, target_is_directory=True)
        except OSError:
            self.skipTest("Enlaces no disponibles")
        self.assertFalse(build_plan(self.folder,CATEGORIES)[0])
        self.assertEqual(len(inspect_folder(self.folder,180)[0]),1)

if __name__ == "__main__":
    unittest.main()
