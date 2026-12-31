// Ponte de teste: lê uma chamada por linha (campos separados por TAB) e escreve o retorno.
using System;
using System.Text;
using ReembolsoPerformer;

static class Ponte
{
    static void Main()
    {
        Console.InputEncoding = Console.OutputEncoding = new UTF8Encoding(false);
        string linha;
        while ((linha = Console.ReadLine()) != null)
        {
            string[] c = linha.Split('\t');
            string saida;
            try
            {
                switch (c[0])
                {
                    case "validar": saida = RegraConferencia.ValidarPedido(c[1], c[2], c[3]); break;
                    case "encontrado": saida = RegraConferencia.FoiEncontrado(c[1], c[2]) ? "sim" : "nao"; break;
                    case "conferir": saida = RegraConferencia.Conferir(c[1], c[2], c[3], c[4], c[5]); break;
                    case "csv": saida = RegraConferencia.LinhaCsv(new DateTime(2026, 1, 2, 3, 4, 5), c[1], c[2]); break;
                    default: throw new ArgumentException(c[0]);
                }
            }
            catch (InvalidOperationException e) { saida = "ERRO_DE_SISTEMA: " + e.Message; }
            Console.WriteLine(saida);
            Console.Out.Flush();
        }
    }
}
