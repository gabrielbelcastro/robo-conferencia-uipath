using System;
using System.Globalization;
using System.Text.RegularExpressions;

namespace ReembolsoPerformer
{
    // Regra de negócio da conferência, sem nenhuma dependência do UiPath.
    // Os fluxos XAML chamam estes métodos nas expressões; os testes compilam este mesmo arquivo.
    // Sintaxe até o C# 5, para compilar com o csc.exe que já vem no Windows.
    //
    // Pedido inconsistente devolve um código (exceção de negócio, não adianta repetir).
    // Tela que não dá para interpretar lança InvalidOperationException (exceção de sistema, vale repetir).
    public static class RegraConferencia
    {
        public const string Conferido = "CONFERIDO";
        public const string NumeroInvalido = "NUMERO_INVALIDO";
        public const string MatriculaVazia = "MATRICULA_VAZIA";
        public const string ValorInvalido = "VALOR_INVALIDO";
        public const string NaoEncontrado = "NAO_ENCONTRADO";
        public const string MatriculaDivergente = "MATRICULA_DIVERGENTE";
        public const string ValorDivergente = "VALOR_DIVERGENTE";
        public const string NaoAprovado = "NAO_APROVADO";

        // Antes de abrir o portal: devolve "" se o pedido pode ser consultado.
        public static string ValidarPedido(string numero, string matricula, string valor)
        {
            if (!Regex.IsMatch(Limpar(numero), "^REE-[0-9]{4}$")) return NumeroInvalido;
            if (Limpar(matricula) == "") return MatriculaVazia;

            decimal lido;
            if (!LerValor(valor, out lido) || lido <= 0) return ValorInvalido;
            return "";
        }

        // A tela tem de falar do pedido que o robô pesquisou. Sem isso, uma página
        // que ainda não atualizou faria o pedido B ser julgado com os dados do A.
        public static bool FoiEncontrado(string situacao, string numero)
        {
            string tela = Limpar(situacao);
            string pedido = "Pedido " + Limpar(numero);
            if (tela == pedido + " encontrado") return true;
            if (tela == pedido + " não encontrado") return false;
            throw new InvalidOperationException(
                "A tela não corresponde ao pedido " + Limpar(numero) + ": \"" + tela + "\"");
        }

        public static string Conferir(
            string matricula, string valor,
            string matriculaPortal, string valorPortal, string aprovacaoPortal)
        {
            decimal pedido, portal;
            if (!LerValor(valor, out pedido)) return ValorInvalido;
            if (!LerValor(valorPortal, out portal))
                throw new InvalidOperationException("Valor ilegível no portal: \"" + valorPortal + "\"");

            string aprovacao = Limpar(aprovacaoPortal);
            if (aprovacao != "Aprovado" && aprovacao != "Recusado" && aprovacao != "Pendente")
                throw new InvalidOperationException("Aprovação desconhecida no portal: \"" + aprovacao + "\"");

            if (!string.Equals(Limpar(matricula), Limpar(matriculaPortal), StringComparison.OrdinalIgnoreCase))
                return MatriculaDivergente;
            if (pedido != portal) return ValorDivergente;
            if (aprovacao != "Aprovado") return NaoAprovado;
            return Conferido;
        }

        public static string Explicar(string codigo)
        {
            switch (codigo)
            {
                case Conferido: return "Planilha e portal batem";
                case NumeroInvalido: return "Número do pedido fora do formato REE-0000";
                case MatriculaVazia: return "Pedido sem matrícula";
                case ValorInvalido: return "Valor da planilha ausente, ambíguo ou não positivo";
                case NaoEncontrado: return "Pedido não existe no portal";
                case MatriculaDivergente: return "Matrícula da planilha difere da do portal";
                case ValorDivergente: return "Valor da planilha difere do valor do portal";
                case NaoAprovado: return "Gestor ainda não aprovou ou recusou o pedido";
                default: throw new ArgumentException("Código desconhecido: " + codigo);
            }
        }

        public const string CabecalhoCsv = "conferido_em;pedido;codigo;motivo";

        public static string LinhaCsv(DateTime quando, string numero, string codigo)
        {
            return string.Join(";", new[] {
                quando.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture),
                CampoCsv(numero), CampoCsv(codigo), CampoCsv(Explicar(codigo)) });
        }

        // Aceita "1234.5" (número do Excel), "1.234,50", "1234,50" e "R$ 1.234,50".
        // "1.234" fica de fora de propósito: pode ser mil e tantos ou um e pouco.
        private static bool LerValor(string texto, out decimal valor)
        {
            string t = Regex.Replace(Limpar(texto), @"^R\$ ?", "");
            if (Regex.IsMatch(t, @"^-?([0-9]{1,3}(\.[0-9]{3})+|[0-9]+),[0-9]{2}$"))
                t = t.Replace(".", "").Replace(",", ".");
            else if (!Regex.IsMatch(t, @"^-?[0-9]+(\.[0-9]{1,2})?$"))
            {
                valor = 0;
                return false;
            }
            return decimal.TryParse(t, NumberStyles.AllowLeadingSign | NumberStyles.AllowDecimalPoint,
                CultureInfo.InvariantCulture, out valor);
        }

        private static string Limpar(string texto)
        {
            return Regex.Replace(texto ?? "", @"\s+", " ").Trim();
        }

        // O apóstrofo impede que o Excel execute como fórmula um texto vindo da planilha.
        private static string CampoCsv(string texto)
        {
            string t = Limpar(texto);
            if (t != "" && "=+-@".IndexOf(t[0]) >= 0) t = "'" + t;
            return t.IndexOfAny(new[] { ';', '"' }) >= 0 ? "\"" + t.Replace("\"", "\"\"") + "\"" : t;
        }
    }
}
