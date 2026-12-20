using System.Windows.Forms;

namespace OblivionAtlas.Desktop;

internal static class Program
{
    [STAThread]
    private static void Main(string[] args)
    {
        ApplicationConfiguration.Initialize();
        try
        {
            Application.Run(new AtlasWindow(args));
        }
        catch (Exception error)
        {
            MessageBox.Show(error.Message, "Oblivion Atlas could not start", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
