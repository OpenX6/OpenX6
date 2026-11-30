"""Exercise the visible Mac workflow and the File menu with real Tk controls."""
import gc
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from openx6 import consumer_app


@unittest.skipUnless(sys.platform == 'darwin', 'macOS Tk acceptance')
class ReaderGUI(unittest.TestCase):
    def test_simple_home_and_module_folder_menu(self):
        gc.collect()
        with tempfile.TemporaryDirectory() as home:
            gui = tk.Tk()
            gui.withdraw()
            def exercise():
                frame = gui.winfo_children()[0]
                controls = frame.winfo_children()
                fields = [w for w in controls if w.winfo_class() == 'TEntry']
                visible = [w.cget('text') for w in controls if w.winfo_class() == 'TButton' and w.grid_info()]
                self.assertEqual(len(visible), 5)
                for label in ('Choose', 'Unpack on my X6', 'Build SD package'):
                    self.assertTrue(any(text.startswith(label) for text in visible))
                menubar = gui.nametowidget(gui.cget('menu'))
                file_menu = gui.nametowidget(menubar.entrycget('File', 'menu'))
                file_menu.invoke(0)
                self.assertEqual(fields[1].get(), '/existing/module-cache')
            try:
                with (patch.object(tk, 'Tk', return_value=gui),
                      patch.object(gui, 'mainloop', exercise),
                      patch.object(consumer_app, 'holder_home', return_value=Path(home)/'Holder'),
                      patch('tkinter.filedialog.askdirectory', return_value='/existing/module-cache'),
                      patch.object(sys, 'argv', ['OpenX6'])):
                    consumer_app.main()
            finally:
                for timer in gui.tk.splitlist(gui.tk.call('after', 'info')):
                    gui.after_cancel(timer)
                gui.destroy()

    def test_actions_stay_visible_in_fixed_window_after_build_and_error(self):
        """Reproduce a sized window, then publish a build with a long path."""
        gc.collect()
        with tempfile.TemporaryDirectory() as home:
            gui = tk.Tk()
            def wait_for(condition):
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    gui.update()
                    if condition(): return
                    time.sleep(.02)
                self.fail('GUI completion timed out')
            def exercise():
                frame = gui.winfo_children()[0]
                controls = frame.winfo_children()
                buttons = {str(w.cget('text')):w for w in controls if w.winfo_class()=='TButton'}
                deploy = buttons['Install via Wi-Fi']
                folder = buttons['Open output folder']
                build = buttons['Build SD package']
                fields = [w for w in controls if w.winfo_class()=='TEntry']
                for widget in fields:
                    gui.setvar(str(widget.cget('textvariable')), '/verified/input')
                gui.update()
                gui.geometry(f'{gui.winfo_width()}x{gui.winfo_height()}')
                self.assertTrue(deploy.instate(['disabled']))
                build.invoke()
                wait_for(lambda: deploy.instate(['!disabled']))
                # A long completed path wraps after the window has been sized.
                gui.geometry('500x180')
                gui.update()
                for button in (folder, deploy):
                    self.assertTrue(button.winfo_ismapped())
                    self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),
                                         gui.winfo_rooty()+gui.winfo_height())
                # Selecting new input invalidates the result, but the buttons
                # remain visible and cannot install the old package.
                menu = gui.nametowidget(gui.cget('menu'))
                file_menu = gui.nametowidget(menu.entrycget('File','menu'))
                file_menu.invoke(0)
                self.assertTrue(deploy.instate(['disabled']))
                self.assertTrue(folder.instate(['disabled']))
                self.assertTrue(deploy.winfo_ismapped())
                build.invoke()
                wait_for(lambda: build.instate(['!disabled']))
                self.assertTrue(deploy.instate(['disabled']))
            try:
                with (patch.object(tk,'Tk',return_value=gui),
                      patch.object(gui,'mainloop',exercise),
                      patch.object(consumer_app,'holder_home',return_value=Path(home)/'Holder'),
                      patch('tkinter.filedialog.askdirectory',return_value=home+'/long-output-folder-'+'x'*150),
                      patch('openx6.consumer.build_sd',side_effect=[{'candidate':'Insta360X6FW.bin'}, RuntimeError('Build failed')]),
                      patch.object(sys,'argv',['OpenX6'])):
                    consumer_app.main()
            finally:
                for timer in gui.tk.splitlist(gui.tk.call('after','info')):
                    gui.after_cancel(timer)
                gui.destroy()
