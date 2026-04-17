' RESET_MYSQL_ROOT.vbs
' Este script se eleva automaticamente como ADMINISTRADOR
' Duplo clique para executar!

Dim objShell, objFSO, strCmd, strTempFile, intResult

Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

' Verificar se rodando como admin
If Not IsAdmin() Then
    ' Se não admin, re-executa como admin
    ElevateToAdmin()
    WScript.Quit
End If

' ===== AGORA RODANDO COMO ADMIN =====

MsgBox "RESET DE SENHA MYSQL ROOT" & vbCrLf & vbCrLf & "Clique OK para iniciar o reset...", vbInformation, "MySQL Reset"

Call ResetMySQLPassword()

MsgBox "✓ RESET CONCLUÍDO!" & vbCrLf & vbCrLf & "Próximo passo:" & vbCrLf & "python test_db_connection.py", vbInformation, "Sucesso"

WScript.Quit

' ===== FUNÇÕES =====

Function IsAdmin()
    Dim objWMI, objItems, objItem
    Set objWMI = GetObject("winmgmts:")
    Set objItems = objWMI.ExecQuery("Select * from Win32_Process where Name='cscript.exe' or Name='wscript.exe'")
    
    For Each objItem in objItems
        If InStr(objItem.CommandLine, "SYSTEM") > 0 Then
            IsAdmin = True
            Exit Function
        End If
    Next
    
    IsAdmin = False
End Function

Sub ElevateToAdmin()
    Dim objShell, strScript
    Set objShell = CreateObject("Shell.Application")
    
    ' Pega o caminho deste script
    strScript = WScript.ScriptFullName
    
    ' Re-executa com privilégios elevados
    objShell.ShellExecute "wscript.exe", Chr(34) & strScript & Chr(34), "", "runas", 1
End Sub

Sub ResetMySQLPassword()
    Dim objShell, objFSO, strTempFile, strSQL, intResult
    
    Set objShell = CreateObject("WScript.Shell")
    Set objFSO = CreateObject("Scripting.FileSystemObject")
    
    ' Caminho do MySQL
    Dim strMySQLPath
    strMySQLPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin"
    
    ' ===== PASSO 1: Parar serviço =====
    WScript.Echo "Passo 1: Parando MySQL80..."
    Call objShell.Run("net stop MySQL80", 0, True)
    Call objShell.Run("timeout /t 2 /nobreak", 0, True)
    
    ' ===== PASSO 2: Iniciar sem autenticação =====
    WScript.Echo "Passo 2: Iniciando MySQL sem autenticação..."
    Call objShell.Run("""" & strMySQLPath & "\mysqld.exe"" --skip-grant-tables", 0, False)
    Call objShell.Run("timeout /t 3 /nobreak", 0, True)
    
    ' ===== PASSO 3: Reset da senha =====
    WScript.Echo "Passo 3: Resetando senha..."
    strTempFile = objFSO.GetSpecialFolder(2) & "\reset_mysql.sql"
    
    ' Criar arquivo SQL
    Dim objFile
    Set objFile = objFSO.CreateTextFile(strTempFile, True)
    objFile.WriteLine "FLUSH PRIVILEGES;"
    objFile.WriteLine "ALTER USER 'root'@'localhost' IDENTIFIED BY '';"
    objFile.WriteLine "EXIT;"
    objFile.Close
    
    ' Executar usando cmd.exe
    Call objShell.Run("cmd.exe /c type """ & strTempFile & """ | """ & strMySQLPath & "\mysql.exe"" -u root", 0, True)
    
    ' Deletar arquivo temporário
    If objFSO.FileExists(strTempFile) Then
        objFSO.DeleteFile strTempFile
    End If
    
    ' ===== PASSO 4: Parar e reiniciar =====
    WScript.Echo "Passo 4: Reiniciando MySQL..."
    Call objShell.Run("taskkill /F /IM mysqld.exe", 0, True)
    Call objShell.Run("timeout /t 2 /nobreak", 0, True)
    Call objShell.Run("net start MySQL80", 0, True)
    Call objShell.Run("timeout /t 3 /nobreak", 0, True)
    
    WScript.Echo "✓ Pronto!"
End Sub
