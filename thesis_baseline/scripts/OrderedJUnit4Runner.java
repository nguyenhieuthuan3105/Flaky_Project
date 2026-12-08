import org.junit.runner.Description;
import org.junit.runner.JUnitCore;
import org.junit.runner.Request;
import org.junit.runner.Result;
import org.junit.runner.manipulation.Filter;
import org.junit.runner.manipulation.Sorter;
import org.junit.runner.notification.Failure;

import java.util.*;

/**
 * Chay mot chuoi test JUnit 4 theo DUNG THU TU chi dinh trong CUNG 1 JVM.
 * - Neu cac test lien tiep cung 1 class: dung Filter + Sorter de @BeforeClass / @AfterClass
 *   chi chay DUNG 1 LAN (chuan xac nhu JUnit 4 / iDFlakies).
 * - Neu khac class: chay tuan tu tung nhom class trong cung 1 JVM de giu trang thai static.
 *
 * Cach dung:
 *   java -cp "<project_classpath>;<dir_of_this_class>" OrderedJUnit4Runner Class1#m1 Class1#m2 ...
 */
public class OrderedJUnit4Runner {
    public static void main(String[] args) throws Exception {
        if (args.length == 0) {
            System.err.println("Usage: OrderedJUnit4Runner Class#method [Class#method ...]");
            System.exit(2);
        }

        // Gom nhom cac test lien tiep cung 1 class de chay chung 1 BlockJUnit4ClassRunner
        List<String> groupClasses = new ArrayList<>();
        List<List<String>> groupMethods = new ArrayList<>();

        for (String spec : args) {
            String[] parts = spec.split("#");
            if (parts.length != 2) {
                System.err.println("Invalid test spec (expected Class#method): " + spec);
                System.exit(2);
            }
            String clsName = parts[0];
            String methodName = parts[1];
            if (!groupClasses.isEmpty() && groupClasses.get(groupClasses.size() - 1).equals(clsName)) {
                groupMethods.get(groupMethods.size() - 1).add(methodName);
            } else {
                groupClasses.add(clsName);
                List<String> ms = new ArrayList<>();
                ms.add(methodName);
                groupMethods.add(ms);
            }
        }

        JUnitCore core = new JUnitCore();
        int totalFailures = 0;

        for (int g = 0; g < groupClasses.size(); g++) {
            String clsName = groupClasses.get(g);
            final List<String> methods = groupMethods.get(g);
            final Map<String, Integer> orderMap = new HashMap<>();
            for (int i = 0; i < methods.size(); i++) {
                orderMap.put(methods.get(i), i);
            }

            System.out.println("[GROUP " + (g + 1) + "/" + groupClasses.size() + "] " + clsName + " -> " + methods);

            Class<?> cls = Class.forName(clsName);
            Request req = Request.aClass(cls)
                .filterWith(new Filter() {
                    @Override
                    public boolean shouldRun(Description d) {
                        if (d.isTest()) {
                            return orderMap.containsKey(d.getMethodName());
                        }
                        for (Description child : d.getChildren()) {
                            if (shouldRun(child)) return true;
                        }
                        return false;
                    }
                    @Override
                    public String describe() {
                        return "Filter methods: " + methods;
                    }
                })
                .sortWith(new Comparator<Description>() {
                    @Override
                    public int compare(Description d1, Description d2) {
                        int i1 = orderMap.getOrDefault(d1.getMethodName(), Integer.MAX_VALUE);
                        int i2 = orderMap.getOrDefault(d2.getMethodName(), Integer.MAX_VALUE);
                        return Integer.compare(i1, i2);
                    }
                });

            Result res = core.run(req);
            System.out.println("  -> Run=" + res.getRunCount() + ", Failures=" + res.getFailureCount() + " (" + res.getRunTime() + " ms)");
            if (!res.wasSuccessful()) {
                totalFailures += res.getFailureCount();
                for (Failure f : res.getFailures()) {
                    System.out.println("  -> FAIL [" + f.getTestHeader() + "]: " + f.getMessage());
                    System.out.println(f.getTrace());
                }
            }
        }

        System.exit(totalFailures == 0 ? 0 : 1);
    }
}
