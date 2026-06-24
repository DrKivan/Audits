using System;

namespace DemoAuditApp
{
    /// <summary>
    /// Aplicación de demostración que valida la edad del usuario
    /// para conceder o denegar el acceso.
    /// </summary>
    class Program
    {
        /// <summary>
        /// Punto de entrada principal de la aplicación.
        /// </summary>
        /// <param name="args">Argumentos de línea de comandos.</param>
        static void Main(string[] args)
        {
            try
            {
                Console.WriteLine("Ingrese su edad:");
                string? input = Console.ReadLine();

                if (!int.TryParse(input, out int edad))
                {
                    Console.WriteLine("Error: debe ingresar un número válido.");
                    return;
                }

                if (edad < 0 || edad > 150)
                {
                    Console.WriteLine("Error: edad fuera de rango válido (0-150).");
                    return;
                }

                if (edad >= 18)
                    Console.WriteLine("Acceso permitido");
                else
                    Console.WriteLine("Acceso denegado");
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"Error inesperado: {ex.Message}");
            }
        }
    }
}
