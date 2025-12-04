import com.sun.net.httpserver.HttpServer;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpExchange;
import de.uniba.wiai.lspi.chord.data.URL;
import de.uniba.wiai.lspi.chord.service.Chord;
import de.uniba.wiai.lspi.chord.service.PropertiesLoader;
import de.uniba.wiai.lspi.chord.service.impl.ChordImpl;
import de.uniba.wiai.lspi.chord.service.Key;
import java.io.IOException;
import java.io.OutputStream;
import java.io.Serializable;
import java.net.InetSocketAddress;
import java.util.Set;
import java.util.Map;
import java.util.HashMap;

// Implementation of Key as per Manual Page 12
class StringKey implements Key {
    private String theString;
    public StringKey(String theString) { this.theString = theString; }
    public byte[] getBytes() { return this.theString.getBytes(); }
    public int hashCode() { return this.theString.hashCode(); }
    public boolean equals(Object o) {
        if (o instanceof StringKey) {
            return ((StringKey) o).theString.equals(this.theString);
        }
        return false;
    }
}

public class OpenChordBridge {
    private static Chord chord;
    private static final String PROTOCOL = URL.KNOWN_PROTOCOLS.get(URL.SOCKET_PROTOCOL);

    public static void main(String[] args) throws Exception {
        // Usage: java OpenChordBridge <BridgePort>
        int bridgePort = Integer.parseInt(args[0]);

        // Load properties (requires chord.properties in classpath)
        PropertiesLoader.loadPropertyFile();

        // Start HTTP Server for Python to talk to
        HttpServer server = HttpServer.create(new InetSocketAddress(bridgePort), 0);
        
        server.createContext("/create", new CreateHandler());
        server.createContext("/join", new JoinHandler());
        server.createContext("/insert", new InsertHandler());
        server.createContext("/retrieve", new RetrieveHandler());
        
        server.setExecutor(null); 
        System.out.println("Java Bridge listening on port " + bridgePort);
        server.start();
    }

    static class CreateHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String ip = params.get("ip");
            String port = params.get("port");
            String response = "Created";
            
            try {
                String urlStr = PROTOCOL + "://" + ip + ":" + port + "/";
                URL localURL = new URL(urlStr);
                chord = new ChordImpl();
                chord.create(localURL);
                System.out.println("Created DHT at " + urlStr);
            } catch (Exception e) {
                e.printStackTrace();
                response = "Error: " + e.getMessage();
            }
            sendResponse(t, response);
        }
    }

    static class JoinHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String ip = params.get("ip");
            String port = params.get("port");
            String bootstrapIp = params.get("contact_ip");
            String bootstrapPort = params.get("contact_port");
            String response = "Joined";

            try {
                String localUrlStr = PROTOCOL + "://" + ip + ":" + port + "/";
                String bootUrlStr = PROTOCOL + "://" + bootstrapIp + ":" + bootstrapPort + "/";
                
                URL localURL = new URL(localUrlStr);
                URL bootstrapURL = new URL(bootUrlStr);
                
                chord = new ChordImpl();
                chord.join(localURL, bootstrapURL);
                System.out.println("Joined DHT via " + bootUrlStr);
            } catch (Exception e) {
                e.printStackTrace();
                response = "Error: " + e.getMessage();
            }
            sendResponse(t, response);
        }
    }

    static class InsertHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String keyStr = params.get("key");
            String valStr = params.get("value");
            String response = "Inserted";

            try {
                StringKey key = new StringKey(keyStr);
                chord.insert(key, valStr);
                System.out.println("Inserted key: " + keyStr);
            } catch (Exception e) {
                e.printStackTrace();
                response = "Error: " + e.getMessage();
            }
            sendResponse(t, response);
        }
    }

    static class RetrieveHandler implements HttpHandler {
        public void handle(HttpExchange t) throws IOException {
            Map<String, String> params = queryToMap(t.getRequestURI().getQuery());
            String keyStr = params.get("key");
            StringBuilder response = new StringBuilder();

            try {
                StringKey key = new StringKey(keyStr);
                Set<Serializable> results = chord.retrieve(key);
                for (Serializable s : results) {
                    response.append(s.toString()).append(";");
                }
            } catch (Exception e) {
                e.printStackTrace();
                response.append("Error: ").append(e.getMessage());
            }
            sendResponse(t, response.toString());
        }
    }

    // Helper methods
    private static void sendResponse(HttpExchange t, String response) throws IOException {
        t.sendResponseHeaders(200, response.length());
        OutputStream os = t.getResponseBody();
        os.write(response.getBytes());
        os.close();
    }

    private static Map<String, String> queryToMap(String query) {
        Map<String, String> result = new HashMap<>();
        if (query == null) return result;
        for (String param : query.split("&")) {
            String[] entry = param.split("=");
            if (entry.length > 1) result.put(entry[0], entry[1]);
        }
        return result;
    }
}