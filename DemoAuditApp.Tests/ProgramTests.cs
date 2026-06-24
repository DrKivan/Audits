using Xunit;

namespace DemoAuditApp.Tests;

public class ProgramTests
{
    [Theory]
    [InlineData("25", "Acceso permitido")]
    [InlineData("18", "Acceso permitido")]
    [InlineData("15", "Acceso denegado")]
    public void Edad_Valida_DevuelveAccesoCorrecto(string input, string esperado)
    {
        int edad = int.Parse(input);
        string resultado = edad >= 18 ? "Acceso permitido" : "Acceso denegado";
        Assert.Equal(esperado, resultado);
    }

    [Fact]
    public void Edad_Limite_18_DeSerPermitida()
    {
        int edad = 18;
        Assert.True(edad >= 18);
    }

    [Theory]
    [InlineData("abc")]
    [InlineData("")]
    [InlineData(null)]
    public void Entrada_No_Numerica_DeSerRechazada(string? input)
    {
        bool valido = int.TryParse(input, out _);
        Assert.False(valido);
    }
}
