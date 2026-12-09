import 'package:flutter/material.dart';

import 'services/api_service.dart';
import 'views/home_view.dart';
import 'views/reports_view.dart';
import 'views/simulation_view.dart';

void main() {
  runApp(const OptimusAquaApp());
}

class OptimusAquaApp extends StatelessWidget {
  const OptimusAquaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Optimus Aqua',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: const Color(0xFF00796B),
        useMaterial3: true,
      ),
      builder: (context, child) => Directionality(
        textDirection: TextDirection.rtl,
        child: child ?? const SizedBox.shrink(),
      ),
      home: const MainShell(),
    );
  }
}

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                gradient: const LinearGradient(
                  colors: [Color(0xFF00ACC1), Color(0xFF00796B)],
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                ),
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.water_drop, color: Colors.white, size: 20),
            ),
            const SizedBox(width: 10),
            const Text(
              'Optimus Aqua',
              style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 0.4),
            ),
          ],
        ),
      ),
      // IndexedStack يحافظ على حالة الشاشات (مثل محادثة الوكلاء في المحاكاة) عند التنقل
      body: ValueListenableBuilder<String?>(
        valueListenable: ApiService.backendOverride,
        builder: (_, backend, simulation) => IndexedStack(
          index: _index,
          children: [
            HomeView(key: ValueKey(('home', backend))),
            ReportsView(key: ValueKey(('reports', backend))),
            simulation!,
          ],
        ),
        child: const SimulationView(),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.agriculture), label: 'المزرعة'),
          NavigationDestination(icon: Icon(Icons.description), label: 'التقارير'),
          NavigationDestination(icon: Icon(Icons.play_circle), label: 'المحاكاة'),
        ],
      ),
    );
  }
}
