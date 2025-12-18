/**
 * The Bridge class provides a Java interface to interact with the OpenChord Chord implementation.
 * 
 * There is not much to this file. This was fully created by following the specification detailed in OpenChord's manual.
 * All it does is initialize a Chord instance and provide methods to interact with it.
 * 
 * This Bridge is then executed by a JVM that is run within Python using jpype1. Then our Python code can directly interact with these methods.
 * 
 * This Bridge implements all of the public methods available in the ChordImpl interface. However, because our application
 * needed some other lower level details, as specified in the README, the OpenChord source code was slightly
 * edited to also make public other methods that were otherwise private. Namely, these methods are the HashFunction
 * functionality, and the findSuccessor.
 * 
 * This file depends on a config that is available in the /config directory. The config available is the default one provided by OpenChord
 */

import java.io.Serializable;
import java.util.Set;

import de.uniba.wiai.lspi.chord.com.Node;
import de.uniba.wiai.lspi.chord.data.ID;
import de.uniba.wiai.lspi.chord.data.URL;
import de.uniba.wiai.lspi.chord.service.Chord;
import de.uniba.wiai.lspi.chord.service.Key;
import de.uniba.wiai.lspi.chord.service.PropertiesLoader;
import de.uniba.wiai.lspi.chord.service.impl.ChordImpl;
import de.uniba.wiai.lspi.chord.service.impl.HashFunction;

public class Bridge {

    private final Chord chord;

    public Bridge() {
        PropertiesLoader.loadPropertyFile();
        this.chord = new ChordImpl();
    }

    public String create(String urlStr) throws Exception {
        URL localURL = new URL(urlStr);
        chord.create(localURL);
        return chord.getURL().toString();
    }

    public String join(String localUrlStr, String bootstrapUrlStr) throws Exception {
        URL localURL = new URL(localUrlStr);
        URL bootstrapURL = new URL(bootstrapUrlStr);
        chord.join(localURL, bootstrapURL);
        return chord.getURL().toString();
    }

    public void insert(String keyStr, String value) throws Exception {
        StringKey key = new StringKey(keyStr);
        chord.insert(key, value);
    }

    public Set<Serializable> retrieve(String keyStr) throws Exception {
        StringKey key = new StringKey(keyStr);
        return chord.retrieve(key);
    }

    public void remove(String keyStr, String value) throws Exception {
        StringKey key = new StringKey(keyStr);
        chord.remove(key, value);
    }

    public String leave() throws Exception {
        URL nodeUrl = chord.getURL();
        chord.leave();
        return nodeUrl.toString();
    }

    public String findSuccessor(String keyStr) throws Exception {
        ChordImpl chordImpl = (ChordImpl) chord;
        StringKey key = new StringKey(keyStr);
        ID id = HashFunction.getHashFunction().getHashKey(key);
        Node successor = chordImpl.findSuccessor(id);
        return successor.getNodeURL().toString();
    }

    public String printEntries() {
        ChordImpl chordImpl = (ChordImpl) chord;
        return chordImpl.printEntries();
    }

    public String printFingerTable() {
        ChordImpl chordImpl = (ChordImpl) chord;
        return chordImpl.printFingerTable();
    }

    public String printSuccessorList() {
        ChordImpl chordImpl = (ChordImpl) chord;
        return chordImpl.printSuccessorList();
    }

    public String printReferences() {
        ChordImpl chordImpl = (ChordImpl) chord;
        return chordImpl.printReferences();
    }

    public String printPredecessor() {
        ChordImpl chordImpl = (ChordImpl) chord;
        return chordImpl.printPredecessor();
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
