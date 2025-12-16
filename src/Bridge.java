import java.io.IOException;
import java.io.OutputStream;
import java.io.Serializable;
import java.net.InetSocketAddress;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;

import de.uniba.wiai.lspi.chord.com.Node;
// Extra imports for Find
import de.uniba.wiai.lspi.chord.data.ID;
import de.uniba.wiai.lspi.chord.data.URL;
import de.uniba.wiai.lspi.chord.service.Chord;
import de.uniba.wiai.lspi.chord.service.Key;
import de.uniba.wiai.lspi.chord.service.PropertiesLoader;
import de.uniba.wiai.lspi.chord.service.impl.ChordImpl;
import de.uniba.wiai.lspi.chord.service.impl.HashFunction;

public class Bridge {

    private static Chord chord;

    public static void main(String[] args) throws IOException {
        String portStr = null;
        String timeoutStr = null;

        if (portStr == null || portStr.isEmpty()) {
            portStr = System.getenv("BRIDGE_PORT");
        }
        if (timeoutStr == null || timeoutStr.isEmpty()) {
            timeoutStr = System.getenv("BRIDGE_TIMEOUT_SECONDS");
        }

        if (portStr == null || portStr.isEmpty()) {
            System.err.println("Set env vars: BRIDGE_PORT, BRIDGE_TIMEOUT_SECONDS");
            System.exit(1);
        }

        int port = -1;
        int timeout = -1;

        try {
            port = Integer.parseInt(portStr);
            if (timeoutStr != null && !timeoutStr.isEmpty()) {
                timeout = Integer.parseInt(timeoutStr);
            }
        } catch (NumberFormatException e) {
            System.err.println("Error: Invalid number format for port or timeout.");
            System.err.println("Set env vars: BRIDGE_PORT, BRIDGE_TIMEOUT_SECONDS");
            System.exit(1);
        }

        // Schedule shutdown if timeout is provided
        if (timeout > 0) {
            System.out.println("Java Bridge will shut down in " + timeout + " seconds.");
            new java.util.Timer().schedule(
                    new java.util.TimerTask() {
                        @Override
                        public void run() {
                            System.out.println("Timeout reached. Shutting down Java Bridge.");
                            System.exit(0);
                        }
                    },
                    timeout * 1000);
        }

        // Load properties as per OpenChord manual
        PropertiesLoader.loadPropertyFile();

        // Init Chord implementation
        chord = new ChordImpl();

        // Start HTTP server
        HttpServer server = HttpServer.create(new InetSocketAddress(port), 0);

        server.createContext("/create", new CreateHandler());
        server.createContext("/join", new JoinHandler());
        server.createContext("/insert", new InsertHandler());
        server.createContext("/retrieve", new RetrieveHandler());
        server.createContext("/remove", new RemoveHandler());
        server.createContext("/leave", new LeaveHandler());
        server.createContext("/find", new FindHandler());

        // Handlers for printing Chord properties
        server.createContext("/print/entries", new PrintEntriesHandler());
        server.createContext("/print/fingertable", new PrintFingerTableHandler());
        server.createContext("/print/successorlist", new PrintSuccessorListHandler());
        server.createContext("/print/references", new PrintReferencesHandler());
        server.createContext("/print/predecessor", new PrintPredecessorHandler());

        server.setExecutor(null);
        System.out.println("Java Bridge started on port " + port + "...");
        server.start();
    }

    private static String buildErrorMessage(String action, String errorMessage, String... args) {
        return "Error: " + chord + " - " + action + " - " + String.join(",", args) + " - " + errorMessage;
    }

    // Helper to convert URL query to Map
    private static Map<String, String> queryToMap(String query) {
        Map<String, String> result = new HashMap<>();
        if (query == null)
            return result;
        for (String param : query.split("&")) {
            String[] entry = param.split("=");
            if (entry.length > 1) {
                result.put(entry[0], entry[1]);
            }
        }
        return result;
    }

    // Helper to send HTTP response
    private static void sendResponse(HttpExchange t, String response, int code) throws IOException {
        t.sendResponseHeaders(code, response.length());
        OutputStream os = t.getResponseBody();
        os.write(response.getBytes());
        os.close();
    }

    // Usage: /create?url=ocsocket://localhost:8080/
    static class CreateHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String urlStr = params.get("url");

            try {
                URL localURL = new URL(urlStr);
                chord.create(localURL);
                URL nodeUrl = chord.getURL();
                sendResponse(t, nodeUrl.toString(), 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("create", e.getMessage(), urlStr), 500);
            }
        }
    }

    // Usage:
    // /join?localUrl=ocsocket://localhost:8181/&bootstrapUrl=ocsocket://localhost:8080/
    static class JoinHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String localStr = params.get("localUrl");
            String bootstrapStr = params.get("bootstrapUrl");

            try {
                URL localURL = new URL(localStr);
                URL bootstrapURL = new URL(bootstrapStr);
                chord.join(localURL, bootstrapURL);
                URL nodeUrl = chord.getURL();
                sendResponse(t, nodeUrl.toString(), 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("join", e.getMessage(), localStr, bootstrapStr), 500);
            }
        }
    }

    // Usage: /insert?key=myKey&value=myData
    static class InsertHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String keyStr = params.get("key");
            String value = params.get("value");

            try {
                StringKey key = new StringKey(keyStr);
                chord.insert(key, value);
                sendResponse(t, "", 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("insert", e.getMessage(), keyStr, value), 500);
            }
        }
    }

    // Usage: /retrieve?key=myKey
    static class RetrieveHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String keyStr = params.get("key");

            try {
                StringKey key = new StringKey(keyStr);
                Set<Serializable> results = chord.retrieve(key);
                sendResponse(t, results.toString(), 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("retrieve", e.getMessage(), keyStr), 500);
            }
        }
    }

    // Usage: /remove?key=myKey&value=myData
    static class RemoveHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String keyStr = params.get("key");
            String value = params.get("value");

            try {
                StringKey key = new StringKey(keyStr);
                chord.remove(key, value);
                sendResponse(t, "", 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("remove", e.getMessage(), keyStr, value), 500);
            }
        }
    }

    // Usage: /leave
    static class LeaveHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            try {
                URL nodeUrl = chord.getURL();
                chord.leave();
                sendResponse(t, nodeUrl.toString(), 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("leave", e.getMessage()), 500);
            }
        }
    }

    // Usage: /find?id=myId
    static class FindHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String keyStr = params.get("key");

            try {
                ChordImpl chordImpl = (ChordImpl) chord;

                StringKey key = new StringKey(keyStr);
                ID id = HashFunction.getHashFunction().getHashKey(key);

                Node successor = chordImpl.findSuccessor(id);
                URL url = successor.getNodeURL();

                sendResponse(t, url.toString(), 200);
            } catch (NullPointerException e) {
                sendResponse(t, buildErrorMessage("find", e.getMessage(), keyStr), 500);
            }
        }
    }

    // Handlers for printing Chord properties
    static class PrintEntriesHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            try {
                ChordImpl chordImpl = (ChordImpl) chord;
                String entries = chordImpl.printEntries();
                sendResponse(t, entries, 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("printEntries", e.getMessage()), 500);
            }
        }
    }

    static class PrintFingerTableHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            try {
                ChordImpl chordImpl = (ChordImpl) chord;
                String fingerTable = chordImpl.printFingerTable();
                sendResponse(t, fingerTable, 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("printFingerTable", e.getMessage()), 500);
            }
        }
    }

    static class PrintSuccessorListHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            try {
                ChordImpl chordImpl = (ChordImpl) chord;
                String successorList = chordImpl.printSuccessorList();
                sendResponse(t, successorList, 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("printSuccessorList", e.getMessage()), 500);
            }
        }
    }

    static class PrintReferencesHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            try {
                ChordImpl chordImpl = (ChordImpl) chord;
                String references = chordImpl.printReferences();
                sendResponse(t, references, 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("printReferences", e.getMessage()), 500);
            }
        }
    }

    static class PrintPredecessorHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            try {
                ChordImpl chordImpl = (ChordImpl) chord;
                String predecessor = chordImpl.printPredecessor();
                sendResponse(t, predecessor, 200);
            } catch (Exception e) {
                sendResponse(t, buildErrorMessage("printPredecessor", e.getMessage()), 500);
            }
        }
    }

    // Required as per the OpenChord manual
    public static class StringKey implements Key {
        private String theString;

        public StringKey(String theString) {
            this.theString = theString;
        }

        public byte[] getBytes() {
            return this.theString.getBytes();
        }

        public int hashCode() {
            return this.theString.hashCode();
        }

        public boolean equals(Object o) {
            if (o instanceof StringKey) {
                return ((StringKey) o).theString.equals(this.theString);
            }
            return false;
        }
    }
}
