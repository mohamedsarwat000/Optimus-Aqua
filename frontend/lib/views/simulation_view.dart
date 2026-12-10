import 'package:flutter/material.dart';

import '../models/models.dart';
import '../services/api_service.dart';

class SimulationView extends StatefulWidget {
  const SimulationView({super.key, this.active = true});

  final bool active;

  @override
  State<SimulationView> createState() => _SimulationViewState();
}

class _SimulationViewState extends State<SimulationView> {
  int _selectedDay = 1;
  int _maxCycleDays = 30;
  String _cropRangeNote = 'دورة افتراضية (30 يوماً)';
  bool _running = false;
  final List<AgentEvent> _events = [];
  ReportItem? _finalReport;
  String? _error;
  int _cropRangeRequest = 0;

  @override
  void initState() {
    super.initState();
    _loadCropCycleRange();
  }

  @override
  void didUpdateWidget(covariant SimulationView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.active && !oldWidget.active && !_running) _loadCropCycleRange();
  }

  Future<void> _loadCropCycleRange() async {
    final request = ++_cropRangeRequest;
    try {
      final results = await Future.wait([
        ApiService.getFields(),
        ApiService.getCrops(),
      ]);
      final fields = results[0] as List<FieldItem>;
      final crops = results[1] as List<CropInfo>;
      final cropMap = {for (final c in crops) c.key: c};
      final plantingDates = {
        for (final field in fields)
          if (field.plantingDate != null) field.id: DateTime.tryParse('${field.plantingDate}T00:00:00Z'),
      };
      DateTime? start;
      for (final date in plantingDates.values.whereType<DateTime>()) {
        if (start == null || date.isBefore(start)) start = date;
      }

      int maxDays = 30;
      final names = <String>[];
      for (final f in fields) {
        final info = cropMap[f.cropType];
        if (info != null) {
          final planted = plantingDates[f.id];
          final offset = planted != null && start != null ? planted.difference(start).inDays : 0;
          final endDay = offset + info.cycleDays;
          if (endDay > maxDays) maxDays = endDay;
          if (!names.contains(info.name)) names.add(info.name);
        }
      }

      if (mounted && request == _cropRangeRequest) {
        setState(() {
          _maxCycleDays = maxDays;
          if (_selectedDay > _maxCycleDays) _selectedDay = _maxCycleDays;
          final cycleNote = names.isEmpty
              ? 'دورة افتراضية (1 إلى 30 يوماً)'
              : 'نطاق دورة المحاصيل المختارة (${names.join("، ")}): 1 إلى $maxDays يوماً';
          _cropRangeNote = start == null
              ? cycleNote
              : '$cycleNote\nاليوم الأول يبدأ من أقدم تاريخ زراعة: ${start.toIso8601String().split('T').first}';
        });
      }
    } catch (_) {
      // الاحتفاظ بالنطاق الافتراضي عند تعذر التحميل
    }
  }

  Future<void> _startSimulation() async {
    // إعادة تعيين محادثة الوكلاء فقط عند بدء محاكاة جديدة
    setState(() {
      _running = true;
      _events.clear();
      _finalReport = null;
      _error = null;
    });

    try {
      await for (final event in ApiService.runSimulation(_selectedDay)) {
        if (!mounted) return;
        setState(() {
          if (event.type == 'agent_message') {
            _events.add(event);
          } else if (event.type == 'report') {
            _finalReport = event.report;
          } else if (event.type == 'error') {
            _error = event.message;
          }
        });
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _running = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Card(
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text('اليوم المختار: اليوم $_selectedDay',
                          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                      const Spacer(),
                      IconButton(
                        onPressed: _running ? null : _loadCropCycleRange,
                        icon: const Icon(Icons.refresh, size: 20),
                        tooltip: 'تحديث نطاق المحاصيل',
                      ),
                    ],
                  ),
                  Text(_cropRangeNote, style: TextStyle(fontSize: 12, color: Colors.grey.shade700)),
                  Slider(
                    value: _selectedDay.toDouble(),
                    min: 1,
                    max: _maxCycleDays.toDouble(),
                    divisions: _maxCycleDays > 1 ? _maxCycleDays - 1 : 1,
                    label: 'اليوم $_selectedDay',
                    onChanged: _running ? null : (v) => setState(() => _selectedDay = v.round()),
                  ),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('اليوم 1', style: TextStyle(fontSize: 12)),
                      Text('اليوم $_maxCycleDays', style: const TextStyle(fontSize: 12)),
                    ],
                  ),
                  const SizedBox(height: 10),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      onPressed: _running ? null : _startSimulation,
                      icon: _running
                          ? const SizedBox(
                              width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.play_arrow),
                      label: Text(_running ? 'جارٍ تشغيل المحاكاة...' : 'بدء المحاكاة'),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text('خطأ: $_error', style: const TextStyle(color: Colors.red)),
            ),
          Text('المحادثة المباشرة بين الوكلاء', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          Expanded(
            child: Container(
              width: double.infinity,
              decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerLowest,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: Colors.grey.shade300),
              ),
              child: _events.isEmpty
                  ? const Center(
                      child: Padding(
                        padding: EdgeInsets.all(16),
                        child: Text('حرّك شريط الأيام واضغط "بدء المحاكاة" لمشاهدة حوار الوكلاء هنا.'),
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.all(10),
                      itemCount: _events.length,
                      itemBuilder: (_, i) {
                        final e = _events[i];
                        return Card(
                          margin: const EdgeInsets.only(bottom: 8),
                          child: ListTile(
                            title: Text('${e.fromAgent} ← ${e.toAgent}',
                                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                            subtitle: Padding(
                              padding: const EdgeInsets.only(top: 4),
                              child: Text(e.message),
                            ),
                          ),
                        );
                      },
                    ),
            ),
          ),
          if (_finalReport != null) ...[
            const SizedBox(height: 10),
            Card(
              color: Colors.teal.withValues(alpha: 0.08),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'التقرير المحفوظ — اليوم ${_finalReport!.dayNumber}${_finalReport!.hasGap ? " (يوجد عجز مائي)" : ""}',
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 4),
                    Text(_finalReport!.summary),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
