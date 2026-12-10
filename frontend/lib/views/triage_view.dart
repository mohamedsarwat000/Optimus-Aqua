import 'dart:async';

import 'package:flutter/material.dart';

import '../models/models.dart';
import '../services/api_service.dart';

class TriageView extends StatefulWidget {
  const TriageView({super.key});

  @override
  State<TriageView> createState() => _TriageViewState();
}

class _TriageViewState extends State<TriageView> {
  static const _presets = {
    'كفاية': 100000,
    'نقص بسيط': 80000,
    'نقص شديد': 40000,
  };

  int _available = 40000;
  int _request = 0;
  Timer? _debounce;
  TriageScenario? _scenario;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadScenario(_available, ++_request);
  }

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }

  void _selectBudget(int available, {bool debounce = false}) {
    _debounce?.cancel();
    final request = ++_request;
    setState(() {
      _available = available;
      _loading = true;
      _error = null;
    });
    if (debounce) {
      _debounce = Timer(
        const Duration(milliseconds: 400),
        () => _loadScenario(available, request),
      );
    } else {
      _loadScenario(available, request);
    }
  }

  Future<void> _loadScenario(int available, int request) async {
    try {
      final scenarios = await ApiService.getTriage(available: available);
      if (!mounted || request != _request) return;
      if (scenarios.isEmpty)
        throw const FormatException('لا توجد بيانات للمقارنة.');
      setState(() {
        _scenario = scenarios.first;
        _loading = false;
      });
    } catch (e) {
      if (!mounted || request != _request) return;
      setState(() {
        _error = 'خطأ: $e';
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final scenario = _scenario;
    final theme = Theme.of(context);
    final cardShape =
        RoundedRectangleBorder(borderRadius: BorderRadius.circular(14));
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          shape: cardShape,
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('عرض توضيحي: الفرز الذكي للمياه',
                    style: theme.textTheme.titleMedium),
                const SizedBox(height: 4),
                Text(
                  'بيانات توضيحية ثابتة (طماطم/قمح)، ليست حقول المزرعة',
                  style: theme.textTheme.bodySmall
                      ?.copyWith(color: Colors.grey.shade700),
                ),
                const SizedBox(height: 12),
                Text('المياه المتاحة: $_available لتر'),
                Slider(
                  value: _available.toDouble(),
                  min: 0,
                  max: 100000,
                  divisions: 100,
                  label: '$_available لتر',
                  onChanged: (value) =>
                      _selectBudget(value.round(), debounce: true),
                ),
                Wrap(
                  spacing: 8,
                  children: [
                    for (final preset in _presets.entries)
                      ChoiceChip(
                        label: Text(preset.key),
                        selected: _available == preset.value,
                        onSelected: (_) => _selectBudget(preset.value),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        if (_loading)
          const Center(child: CircularProgressIndicator())
        else if (_error != null)
          Column(
            children: [
              Text(_error!, style: TextStyle(color: theme.colorScheme.error)),
              TextButton(
                  onPressed: () => _selectBudget(_available),
                  child: const Text('إعادة المحاولة')),
            ],
          )
        else if (scenario != null) ...[
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: _caseBadge(scenario.caseNumber),
          ),
          for (final field in scenario.fields) ...[
            Card(
              shape: cardShape,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(field.name, style: theme.textTheme.titleMedium),
                    Text('الاحتياج: ${field.need} لتر'),
                    const SizedBox(height: 12),
                    _resultRow('النظام العادي', field.normal),
                    const SizedBox(height: 12),
                    _resultRow('نظامنا', field.smart, smart: true),
                  ],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsetsDirectional.fromSTEB(16, 4, 16, 12),
              child: Text(field.reasonAr,
                  style: TextStyle(color: Colors.grey.shade700)),
            ),
          ],
          Card(
            color: Colors.teal.withValues(alpha: 0.08),
            shape: cardShape,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Text(scenario.summaryAr),
            ),
          ),
        ],
      ],
    );
  }

  Widget _caseBadge(int caseNumber) {
    final (label, color) = switch (caseNumber) {
      1 => ('المياه كافية', Colors.green.shade800),
      2 => ('نقص بسيط', Colors.orange.shade900),
      3 => ('نقص شديد', Colors.red.shade700),
      _ => ('الحالة غير متاحة', Colors.grey.shade700),
    };
    return _badge(label, color);
  }

  Widget _resultRow(String label, TriageResult result, {bool smart = false}) {
    final (status, color) = switch (result) {
      TriageResult(:final pct) when smart && pct >= 100 => (
          '✅ كامل',
          Colors.teal.shade800
        ),
      TriageResult(deferred: true) when smart => (
          '⏸ مؤجل',
          Colors.grey.shade700
        ),
      _ when smart => ('⚠ جزئي', Colors.orange.shade900),
      TriageResult(belowMin: true) => ('تحت الحد الأدنى', Colors.red.shade700),
      _ => (null, Colors.teal.shade700),
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text(label, style: const TextStyle(fontWeight: FontWeight.bold)),
            Text('${result.liters} لتر (${result.pct.toStringAsFixed(1)}%)'),
            if (status != null) _badge(status, color),
          ],
        ),
        const SizedBox(height: 6),
        LinearProgressIndicator(
          value: (result.pct / 100).clamp(0.0, 1.0).toDouble(),
          color: color,
          borderRadius: BorderRadius.circular(4),
        ),
      ],
    );
  }

  Widget _badge(String label, Color color) {
    return Chip(
      label: Text(label, style: TextStyle(color: color)),
      backgroundColor: color.withValues(alpha: 0.10),
      side: BorderSide.none,
      visualDensity: VisualDensity.compact,
    );
  }
}
