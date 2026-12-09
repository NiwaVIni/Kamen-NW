// Lancador do assistente de voz: abre venv\Scripts\pythonw.exe assistente.py
// na mesma pasta do .exe (ou em %USERPROFILE%\AssistenteVoz). Sem janela de console.
using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Windows.Forms;

class KamenNW
{
    [STAThread]
    static void Main()
    {
        bool jaExiste = false;
        try { Mutex.OpenExisting("AssistenteVozHenshin"); jaExiste = true; } catch { }
        if (jaExiste)
        {
            MessageBox.Show("O assistente já está aberto (ícone perto do relógio).\nDiga \"Henshin\" para ativar.",
                            "Kamen NW", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }

        string pasta = AppDomain.CurrentDomain.BaseDirectory;
        if (!File.Exists(Path.Combine(pasta, "assistente.py")))
            pasta = Path.GetDirectoryName(pasta.TrimEnd('\\'));
        if (pasta == null || !File.Exists(Path.Combine(pasta, "assistente.py")))
            pasta = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "AssistenteVoz");

        string py = Path.Combine(pasta, @"venv\Scripts\pythonw.exe");
        string script = Path.Combine(pasta, "assistente.py");
        if (!File.Exists(py) || !File.Exists(script))
        {
            MessageBox.Show("Não encontrei o assistente em:\n" + pasta + "\n\nRode o instalar.bat primeiro.",
                            "Kamen NW", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }

        var info = new ProcessStartInfo(py, "\"" + script + "\"");
        info.WorkingDirectory = pasta;
        info.UseShellExecute = true;  // igual ao 'start' do iniciar.bat (com false o Python travou na partida)
        Process.Start(info);
    }
}
