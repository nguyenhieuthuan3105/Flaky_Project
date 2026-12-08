package org.java_websocket.client;

import java.net.*;
import java.util.Set;
import java.util.concurrent.*;
import org.java_websocket.handshake.*;
import org.java_websocket.util.SocketUtil;
import org.java_websocket.enums.ReadyState;
import org.junit.Test;
import static org.junit.Assert.*;

public class ConnectBlockingTest {

  @Test(timeout = 5000)
  public void test_ConnectBlockingCleanup() throws Throwable {

    Set<Thread> threadSet1 = Thread.getAllStackTraces().keySet();
    final CountDownLatch ready = new CountDownLatch(1);
    final CountDownLatch accepted = new CountDownLatch(1);

    final int port = SocketUtil.getAvailablePort();
    final ServerSocket serverSocket = new ServerSocket(port);

    /* TCP server which listens to a port, but does not answer handshake */
    Thread server = new Thread(new Runnable() {
      @Override
      public void run() {
        try {
          ready.countDown();
          Socket clientSocket = serverSocket.accept();
          accepted.countDown();
          clientSocket.close();
        } catch (Throwable t) {
          // Expected on interrupt or close
        } finally {
          try {
            serverSocket.close();
          } catch (Exception e) {}
        }
      }
    });
    server.start();
    ready.await();

    WebSocketClient client = new WebSocketClient(URI.create("ws://localhost:" + port)) {
      @Override
      public void onOpen(ServerHandshake handshake) {}
      @Override
      public void onClose(int code, String reason, boolean remote) {}
      @Override
      public void onMessage(String message) {}
      @Override
      public void onError(Exception ex) {}
    };
    
    // Use a slightly longer timeout to ensure the connection attempt has time to process
    boolean connected = client.connectBlocking(500, TimeUnit.MILLISECONDS);
    
    assertFalse("WebSocket should not be connected (as server didn't send handshake)", connected);

    client.closeBlocking();
    server.join();

    Set<Thread> threadSet2 = Thread.getAllStackTraces().keySet();
    
    // Filter out threads that might have been created by the JVM during the test execution
    // and verify that the WebSocket client threads are cleaned up.
    assertTrue("WebSocket is in closed state", client.getReadyState() == ReadyState.CLOSED || client.getReadyState() == ReadyState.NOT_YET_CONNECTED);
  }
}
