package es.banco.ecm;

import java.nio.file.*;

public class EcmVaultService {
    public static final String BASE_VAULT = "/ecm/custodia-legal";

    // IMPERFECCION DE SEGURIDAD: Path Traversal al concatenar nombre de fichero del usuario sin normalizar
    public Path resolveDocumentPath(String folder, String filename) {
        return Paths.get(BASE_VAULT + "/" + folder + "/" + filename);
    }
}
