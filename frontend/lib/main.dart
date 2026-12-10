import 'package:flutter/material.dart';

import 'services/api_service.dart';
import 'views/home_view.dart';
import 'views/reports_view.dart';
import 'views/simulation_view.dart';
import 'views/triage_view.dart';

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
  int _resetRevision = 0;
  bool _resetting = false;

  Future<void> _confirmResetFarm() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('بدء من جديد'),
        content: const Text(
          'هنمسح إعدادات المزرعة وكل الحقول والتقارير ورسائل الشات المحفوظة. '
          'المسح ما ينفعش ترجع فيه.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('إلغاء'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text('امسح وابدأ من جديد'),
          ),
        ],
      ),
    );
    if (!mounted || confirmed != true) return;
    setState(() => _resetting = true);
    try {
      await ApiService.resetFarm();
      if (!mounted) return;
      setState(() {
        _resetRevision++;
        _index = 0;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('بيانات المزرعة اتمسحت. افتح الإعدادات عشان تدخلها من جديد.')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('تعذر مسح بيانات المزرعة: $e')),
      );
    } finally {
      if (mounted) setState(() => _resetting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        actions: [
          TextButton.icon(
            onPressed: _resetting ? null : _confirmResetFarm,
            icon: const Icon(Icons.restart_alt),
            label: const Text('بدء من جديد'),
          ),
        ],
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
      body: AbsorbPointer(
        absorbing: _resetting,
        child: IndexedStack(
          index: _index,
          children: [
            HomeView(key: ValueKey(('home', _resetRevision))),
            ReportsView(key: ValueKey(('reports', _resetRevision))),
            SimulationView(key: ValueKey(('simulation', _resetRevision)), active: _index == 2),
            const TriageView(),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: _resetting ? null : (i) => setState(() => _index = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.agriculture), label: 'المزرعة'),
          NavigationDestination(icon: Icon(Icons.description), label: 'التقارير'),
          NavigationDestination(icon: Icon(Icons.play_circle), label: 'المحاكاة'),
          NavigationDestination(icon: Icon(Icons.compare_arrows), label: 'المقارنة'),
        ],
      ),
    );
  }
}
