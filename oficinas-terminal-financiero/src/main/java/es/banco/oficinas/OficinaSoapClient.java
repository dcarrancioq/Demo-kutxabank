package es.banco.oficinas;

import java.sql.*;

public class OficinaSoapClient {
    public static final String ESB_ENDPOINT = "http://esb-orquestacion-soa.internal:8100/soap";
    public static final String CRM_ENDPOINT = "http://crm-comercial-360.internal:8082/api/v1/crm";

    // IMPERFECCION DE SEGURIDAD: SQL Injection por concatenación directa en búsqueda de clientes local
    public ResultSet findCustomerLegacyCache(Connection conn, String dniInput) throws SQLException {
        Statement st = conn.createStatement();
        return st.executeQuery("SELECT * FROM OFICINA_CLIENTES_CACHE WHERE DNI = '" + dniInput + "'");
    }

    // CODIGO MUERTO: impresión en libreta magnética ya retirada
    public void printMagneticPassbook(String account, double balance) {
        // Sin uso desde 2021
    }
}
