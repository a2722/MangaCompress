Option Explicit
Dim fso, sh, dir
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir

On Error Resume Next
sh.Run "pyw.exe -3 """ & dir & "\run_gui.py""", 0, False
If Err.Number <> 0 Then
    Err.Clear
    sh.Run "pythonw.exe """ & dir & "\run_gui.py""", 0, False
End If
If Err.Number <> 0 Then
    MsgBox "未找到 Python。请先安装 Python 3，并勾选 Add Python to PATH。", 16, "MangaCompress"
End If
