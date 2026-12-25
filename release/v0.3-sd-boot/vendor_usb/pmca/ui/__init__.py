"""Gui related classes"""

import threading
from queue import Queue, Empty
from tkinter import *
from tkinter.ttk import *
from tkinter.filedialog import askopenfilename
from tkinter.simpledialog import Dialog

class UiRoot(Tk):
 _QUEUE_EVENT = '<<UiQueue>>'

 def __init__(self):
  Tk.__init__(self)
  self._queue = Queue()
  self._queueLock = threading.Lock()
  self._wakePending = False
  try:
   self.winfo_id()
  except Exception:
   pass
  self.bind(self._QUEUE_EVENT, self._processQueue)
  self.after(0, self._processQueue)

 def _scheduleWakeup(self):
  try:
   self.event_generate(self._QUEUE_EVENT, when='tail')
  except Exception:
   try:
    self.after(10, self._processQueue)
   except Exception:
    with self._queueLock:
     self._wakePending = False

 def run(self, func):
  """Post functions to run them on the main thread"""
  with self._queueLock:
   self._queue.put(func)
   if self._wakePending:
    return
   self._wakePending = True
  self._scheduleWakeup()

 def _processQueue(self, event=None):
  reschedule = False
  try:
   while True:
    while True:
     try:
      func = self._queue.get(block=False)
     except Empty:
      break
     func()
    with self._queueLock:
     if self._queue.empty():
      self._wakePending = False
      return
  finally:
   if self._wakePending:
    with self._queueLock:
     if self._queue.empty():
      self._wakePending = False
     else:
      reschedule = True
    if reschedule:
     self._scheduleWakeup()


class UiFrame(Frame):
 def run(self, func):
  self.master.run(func)


class UiDialog(Dialog):
 def run(self, func):
  self.master.run(func)

 def buttonbox(self):
  pass


class BackgroundTask(object):
 """Similar to Android's AsyncTask"""
 def __init__(self, ui):
  self.ui = ui

 def doBefore(self):
  """Runs on the main thread, returns arg"""
  pass
 def do(self, arg):
  """Runs on a separate thread, returns result"""
  pass
 def doAfter(self, result):
  """Runs on the main thread again"""
  pass

 def run(self):
  """Invoke this on the main thread only"""
  arg = self.doBefore()
  threading.Thread(target=self._onThread, args=[arg]).start()

 def _onThread(self, arg):
  result = self.do(arg)
  self.ui.run(lambda: self.doAfter(result))


class ScrollingText(Frame):
 """A wrapper for a Text widget with a scrollbar"""
 def __init__(self, parent):
  Frame.__init__(self, parent)
  Grid.columnconfigure(self, 0, weight=1)
  Grid.rowconfigure(self, 0, weight=1)
  self.scrollbar = Scrollbar(self)
  self.scrollbar.grid(row=0, column=1, sticky=N+S)
  self.text = Text(self, wrap=WORD, yscrollcommand=self.scrollbar.set)
  self.text.grid(row=0, column=0, sticky=N+S+W+E)
  self.scrollbar.config(command=self.text.yview)
