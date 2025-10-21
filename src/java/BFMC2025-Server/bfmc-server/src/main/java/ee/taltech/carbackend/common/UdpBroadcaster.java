package ee.taltech.carbackend.common;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.SocketException;
import java.util.Enumeration;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class UdpBroadcaster {

  private static final int UDP_PORT = 9001;
  private static final int TCP_PORT = 8080;

  @Scheduled(fixedRate = 1000)
  public void broadcast() {
    try {
      Enumeration<NetworkInterface> interfaces = NetworkInterface.getNetworkInterfaces();
      while (interfaces.hasMoreElements()) {
        NetworkInterface networkInterface = interfaces.nextElement();

        if (!networkInterface.isUp() || networkInterface.isLoopback()) {
          continue;
        }

        for (InterfaceAddress address : networkInterface.getInterfaceAddresses()) {
          InetAddress localAddr = address.getAddress();

          if (!(localAddr instanceof Inet4Address)) {
            continue;
          }

          try (DatagramSocket socket = new DatagramSocket(UDP_PORT, localAddr)) {
            socket.setBroadcast(true);
            String message = "Mechatech server port:" + TCP_PORT;
            byte[] buffer = message.getBytes();

            DatagramPacket packet = new DatagramPacket(
                buffer,
                buffer.length,
                InetAddress.getByName("255.255.255.255"),
                UDP_PORT
            );

            socket.send(packet);
            System.out.println("Sent from " + localAddr.getHostAddress());
          } catch (Exception ex) {
            System.err.println("Failed to send from " + localAddr.getHostAddress());
            ex.printStackTrace();
          }
        }
      }
    } catch (SocketException e) {
      e.printStackTrace();
    }
  }
}