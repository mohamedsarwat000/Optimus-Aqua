import 'package:flutter/material.dart';

import '../models/models.dart';
import '../services/api_service.dart';

class ReportsView extends StatefulWidget {
  const ReportsView({super.key});

  @override
  State<ReportsView> createState() => _ReportsViewState();
}

class _ReportsViewState extends State<ReportsView> {
  List<ReportItem> _reports = [];
  int? _selectedDay;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadReports();
  }

  Future<void> _loadReports() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final list = await ApiService.getReports(dayNumber: _selectedDay);
      setState(() => _reports = list);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _loading = false);
    }
  }

  void _openReportDetails(ReportItem report) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => _ReportDetailView(report: report)),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        children: [
          Row(
            children: [
              const Text('تصفية حسب اليوم: ', style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(width: 8),
              DropdownButton<int?>(
                value: _selectedDay,
                items: [
                  const DropdownMenuItem<int?>(value: null, child: Text('كل الأيام')),
                  ...List.generate(
                    180,
                    (i) => DropdownMenuItem<int?>(value: i + 1, child: Text('اليوم ${i + 1}')),
                  ),
                ],
                onChanged: (v) {
                  setState(() => _selectedDay = v);
                  _loadReports();
                },
              ),
              const Spacer(),
              IconButton(onPressed: _loadReports, icon: const Icon(Icons.refresh)),
            ],
          ),
          const SizedBox(height: 12),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(child: Text('خطأ: $_error'))
                    : _reports.isEmpty
                        ? const Center(child: Text('لا توجد تقارير محفوظة بعد. قم بتشغيل المحاكاة أولاً.'))
                        : ListView.builder(
                            itemCount: _reports.length,
                            itemBuilder: (_, i) {
                              final r = _reports[i];
                              return Card(
                                margin: const EdgeInsets.only(bottom: 10),
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                                child: ListTile(
                                  contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                                  onTap: () => _openReportDetails(r),
                                  leading: CircleAvatar(
                                    backgroundColor: r.hasGap
                                        ? Colors.red.withValues(alpha: 0.12)
                                        : Colors.teal.withValues(alpha: 0.12),
                                    child: Text(
                                      '${r.dayNumber}',
                                      style: TextStyle(
                                        fontWeight: FontWeight.bold,
                                        color: r.hasGap ? Colors.red : const Color(0xFF00796B),
                                      ),
                                    ),
                                  ),
                                  title: Row(
                                    children: [
                                      Text('تقرير اليوم ${r.dayLabel}',
                                          style: const TextStyle(fontWeight: FontWeight.bold)),
                                      const SizedBox(width: 8),
                                      if (r.hasGap)
                                        Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: Colors.red.withValues(alpha: 0.12),
                                            borderRadius: BorderRadius.circular(12),
                                          ),
                                          child: const Text('عجز مائي',
                                              style: TextStyle(fontSize: 11, color: Colors.red)),
                                        ),
                                    ],
                                  ),
                                  subtitle: Padding(
                                    padding: const EdgeInsets.only(top: 6),
                                    child: Text(
                                      r.summary,
                                      maxLines: 2,
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                                  trailing: const Icon(Icons.chevron_right),
                                ),
                              );
                            },
                          ),
          ),
        ],
      ),
    );
  }
}

class _ReportDetailView extends StatelessWidget {
  final ReportItem report;

  const _ReportDetailView({required this.report});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('تفاصيل تقرير اليوم ${report.dayLabel}')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text('اليوم ${report.dayLabel}',
                          style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
                      const Spacer(),
                      Text(report.createdAt, style: Theme.of(context).textTheme.bodySmall),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    decoration: BoxDecoration(
                      color: report.hasGap
                          ? Colors.red.withValues(alpha: 0.12)
                          : Colors.green.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      report.hasGap ? 'تنبيه: يوجد عجز مائي في هذا اليوم' : 'الحالة: المياه متوفرة ولا يوجد عجز',
                      style: TextStyle(
                        fontWeight: FontWeight.bold,
                        color: report.hasGap ? Colors.red.shade700 : Colors.green.shade800,
                      ),
                    ),
                  ),
                  const Divider(height: 24),
                  SelectableText(report.summary, style: const TextStyle(fontSize: 15, height: 1.6)),
                  if (report.nextDayInstruction.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    const Text('تعليمات الغد', style: TextStyle(fontWeight: FontWeight.bold)),
                    SelectableText(report.nextDayInstruction),
                  ],
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
