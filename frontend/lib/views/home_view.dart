import 'dart:convert';

import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';

import '../models/models.dart';
import '../services/api_service.dart';
import '../services/geo_service.dart';

class HomeView extends StatefulWidget {
  const HomeView({super.key});

  @override
  State<HomeView> createState() => _HomeViewState();
}

class _HomeViewState extends State<HomeView> {
  Farm? _farm;
  List<FieldItem> _fields = [];
  List<CropInfo> _crops = [];
  bool _loading = true;
  String? _error;

  bool _showFields = false;
  bool _chatExpanded = false;

  final _chatCtrl = TextEditingController();
  final List<Map<String, String>> _chatMessages = [];
  bool _chatLoading = false;
  String? _chatImage;
  String? _chatImageName;
  final List<Map<String, String>> _chatHistory = [];

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  @override
  void dispose() {
    _chatCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadData() async {
    if (!mounted) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        ApiService.getFarm(),
        ApiService.getFields(),
        ApiService.getCrops(),
      ]);
      if (!mounted) return;
      setState(() {
        _farm = results[0] as Farm;
        _fields = results[1] as List<FieldItem>;
        _crops = results[2] as List<CropInfo>;
      });
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  CropInfo? _findCrop(String key) {
    for (final c in _crops) {
      if (c.key == key) return c;
    }
    return null;
  }

  String _refillLabel(String period) {
    switch (period) {
      case 'week':
        return 'أسبوعياً';
      case 'month':
        return 'شهرياً';
      default:
        return 'يومياً';
    }
  }

  Future<double?> _estimatePumpFlow() {
    var horsepower = '20';
    var head = '';
    var efficiency = '95';
    return showDialog<double>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setDialogState) {
          final power = double.tryParse(horsepower);
          final lift = double.tryParse(head);
          final percent = double.tryParse(efficiency);
          final valid = power != null && power.isFinite && power > 0 &&
              lift != null && lift.isFinite && lift > 0 &&
              percent != null && percent.isFinite && percent > 0 && percent <= 100;
          final estimate = valid ? power * 745.7 * (percent / 100) / (9.81 * lift) * 3600 : null;
          final flow = estimate != null && estimate.isFinite ? estimate : null;

          return AlertDialog(
            title: const Text('تقدير معدل الضخ للديمو'),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TextFormField(
                    initialValue: horsepower,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(labelText: 'قدرة المضخة (حصان)'),
                    onChanged: (value) => setDialogState(() => horsepower = value),
                  ),
                  TextFormField(
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(
                      labelText: 'ارتفاع الضخ الكلي المفترض (متر)',
                      hintText: 'مثال للديمو: 165',
                    ),
                    onChanged: (value) => setDialogState(() => head = value),
                  ),
                  const Text('اكتب ارتفاع الضخ مع الضغط وفواقد المواسير. عمق مدخل السحب لوحده ما يحددوش.'),
                  TextFormField(
                    initialValue: efficiency,
                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                    decoration: const InputDecoration(labelText: 'الكفاءة المفترضة (%)'),
                    onChanged: (value) => setDialogState(() => efficiency = value),
                  ),
                  const SizedBox(height: 12),
                  const Text('ده تقدير تجريبي. استخدم معدل الضخ المقاس للري الفعلي.'),
                  if (flow != null)
                    Text(
                      '${(flow / 60).toStringAsFixed(1)} لتر/دقيقة، ${flow.toStringAsFixed(0)} لتر/ساعة',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                ],
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('إلغاء')),
              FilledButton(
                onPressed: flow == null ? null : () => Navigator.of(context).pop(flow),
                child: const Text('استخدم التقدير'),
              ),
            ],
          );
        },
      ),
    );
  }

  Future<void> _openFarmDialog() async {
    final farm = _farm ??
        Farm(
          name: 'مزرعتي',
          location: '',
          totalArea: 0,
          soilType: '',
          specs: '',
          waterSourceType: 'container',
          dailyWaterSupply: 0,
          containerCurrentLevel: 0,
          containerRefillPeriod: 'day',
        );

    final nameCtrl = TextEditingController(text: farm.name);
    final locCtrl = TextEditingController(text: farm.location);
    final areaCtrl = TextEditingController(text: farm.totalArea.toString());
    final specsCtrl = TextEditingController(text: farm.specs);
    final supplyCtrl = TextEditingController(text: farm.dailyWaterSupply.toString());
    final levelCtrl = TextEditingController(text: farm.containerCurrentLevel.toString());
    final formKey = GlobalKey<FormState>();
    var pumpHours = farm.pumpAvailableHours?.toString() ?? '';
    String waterType = farm.waterSourceType;
    String refillPeriod = farm.containerRefillPeriod;
    String irrigationMethod = farm.irrigationMethod ?? '';
    const soilOptions = ['طينية', 'رملية', 'طميية', 'رملية طينية', 'جيرية', 'أخرى'];
    String soilType = soilOptions.contains(farm.soilType) ? farm.soilType : 'رملية طينية';

    List<Map<String, String>> locResults = [];
    bool locBusy = false;
    String? locError;

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          Future<void> doSearch() async {
            final q = locCtrl.text.trim();
            if (q.isEmpty) return;
            setDialogState(() {
              locBusy = true;
              locError = null;
            });
            try {
              final res = await ApiService.searchLocation(q);
              setDialogState(() {
                locResults = res;
                if (res.isEmpty) locError = 'لم يتم العثور على نتائج لهذا الموقع.';
              });
            } catch (e) {
              setDialogState(() => locError = 'تعذر البحث عن الموقع: $e');
            } finally {
              setDialogState(() => locBusy = false);
            }
          }

          Future<void> doLiveLocation() async {
            setDialogState(() {
              locBusy = true;
              locError = null;
              locResults = [];
            });
            try {
              final pos = await getBrowserLocation();
              final name = await ApiService.reverseLocation(pos.lat, pos.lon);
              setDialogState(() => locCtrl.text = name);
            } catch (e) {
              setDialogState(() => locError = e.toString().replaceFirst('Exception: ', ''));
            } finally {
              setDialogState(() => locBusy = false);
            }
          }

          return AlertDialog(
            title: const Text('إعدادات المزرعة'),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TextField(controller: nameCtrl, decoration: const InputDecoration(labelText: 'اسم المزرعة')),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: locCtrl,
                          onSubmitted: (_) => doSearch(),
                          decoration: const InputDecoration(
                            labelText: 'الموقع (ابحث يدوياً أو استخدم موقعك)',
                            hintText: 'مثال: القاهرة، الفيوم، الدلتا...',
                          ),
                        ),
                      ),
                      IconButton(
                        onPressed: locBusy ? null : doSearch,
                        icon: const Icon(Icons.search),
                        tooltip: 'بحث عن الموقع',
                      ),
                      IconButton(
                        onPressed: locBusy ? null : doLiveLocation,
                        icon: const Icon(Icons.my_location, color: Color(0xFF00796B)),
                        tooltip: 'تحديد موقعي الحالي',
                      ),
                    ],
                  ),
                  if (locBusy)
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 6),
                      child: LinearProgressIndicator(),
                    ),
                  if (locError != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 4),
                      child: Text(locError!, style: const TextStyle(color: Colors.red, fontSize: 12)),
                    ),
                  if (locResults.isNotEmpty)
                    Container(
                      margin: const EdgeInsets.only(top: 6),
                      decoration: BoxDecoration(
                        border: Border.all(color: Colors.grey.shade300),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: locResults
                            .map((r) => ListTile(
                                  dense: true,
                                  leading: const Icon(Icons.place, size: 18),
                                  title: Text(r['display_name'] ?? '', style: const TextStyle(fontSize: 12)),
                                  onTap: () => setDialogState(() {
                                    locCtrl.text = r['display_name'] ?? '';
                                    locResults = [];
                                  }),
                                ))
                            .toList(),
                      ),
                    ),
                  TextField(
                    controller: areaCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'المساحة الإجمالية (متر مربع)'),
                  ),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    initialValue: soilType,
                    decoration: const InputDecoration(labelText: 'نوع التربة'),
                    items: soilOptions.map((s) => DropdownMenuItem(value: s, child: Text(s))).toList(),
                    onChanged: (v) => setDialogState(() => soilType = v ?? soilOptions.first),
                  ),
                  const SizedBox(height: 10),
                  DropdownButtonFormField<String>(
                    initialValue: waterType,
                    decoration: const InputDecoration(labelText: 'نوع مصدر المياه'),
                    items: const [
                      DropdownMenuItem(value: 'container', child: Text('خزان مياه')),
                      DropdownMenuItem(value: 'pump', child: Text('مضخة / موتور مياه')),
                    ],
                    onChanged: (v) {
                      if (v == null || v == waterType) return;
                      setDialogState(() {
                        waterType = v;
                        supplyCtrl.text = v == farm.waterSourceType
                            ? farm.dailyWaterSupply.toString()
                            : '';
                      });
                    },
                  ),
                  TextField(
                    controller: supplyCtrl,
                    keyboardType: TextInputType.number,
                    decoration: InputDecoration(
                      labelText: waterType == 'container'
                          ? 'سعة الخزان الكاملة (لتر)'
                          : 'معدل ضخ المضخة (لتر / ساعة)',
                    ),
                  ),
                  if (waterType == 'pump')
                    TextButton(
                      onPressed: () async {
                        final estimatedFlow = await _estimatePumpFlow();
                        if (!ctx.mounted || estimatedFlow == null) return;
                        supplyCtrl.text = estimatedFlow.toStringAsFixed(0);
                      },
                      child: const Text('تقدير معدل الضخ للديمو'),
                    ),
                  if (waterType == 'pump')
                    Form(
                      key: formKey,
                      child: TextFormField(
                        initialValue: pumpHours,
                        keyboardType: const TextInputType.numberWithOptions(decimal: true),
                        decoration: const InputDecoration(
                          labelText: 'ساعات تشغيل المضخة المتاحة يومياً',
                          helperText: 'اختياري. يتحدد المتاح بضرب الساعات في معدل الضخ.',
                        ),
                        onChanged: (value) => pumpHours = value.trim(),
                        validator: (value) {
                          final text = value?.trim() ?? '';
                          if (text.isEmpty) return null;
                          final hours = double.tryParse(text);
                          return hours != null && hours.isFinite && hours >= 0 && hours <= 24
                              ? null
                              : 'اكتب عدد ساعات من 0 إلى 24.';
                        },
                      ),
                    ),
                  if (waterType == 'container') ...[
                    TextField(
                      controller: levelCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'المستوى الحالي للمياه في الخزان (لتر)'),
                    ),
                    const SizedBox(height: 10),
                    DropdownButtonFormField<String>(
                      initialValue: refillPeriod,
                      decoration: const InputDecoration(labelText: 'موعد إعادة ملء الخزان'),
                      items: const [
                        DropdownMenuItem(value: 'day', child: Text('يومياً')),
                        DropdownMenuItem(value: 'week', child: Text('أسبوعياً')),
                        DropdownMenuItem(value: 'month', child: Text('شهرياً')),
                      ],
                      onChanged: (v) => setDialogState(() => refillPeriod = v ?? 'day'),
                    ),
                  ],
                  DropdownButtonFormField<String>(
                    initialValue: irrigationMethod,
                    decoration: const InputDecoration(labelText: 'طريقة الري'),
                    items: const [
                      DropdownMenuItem(value: '', child: Text('غير محددة')),
                      DropdownMenuItem(value: 'drip', child: Text('تنقيط')),
                      DropdownMenuItem(value: 'sprinkler', child: Text('رش')),
                      DropdownMenuItem(value: 'surface', child: Text('غمر')),
                    ],
                    onChanged: (value) => setDialogState(() => irrigationMethod = value ?? ''),
                  ),
                  const SizedBox(height: 8),
                  TextField(
                    controller: specsCtrl,
                    maxLines: 2,
                    decoration: const InputDecoration(labelText: 'ملاحظات المزرعة'),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('إلغاء')),
              FilledButton(
                onPressed: () {
                  if (formKey.currentState?.validate() != false) Navigator.pop(ctx, true);
                },
                child: const Text('حفظ'),
              ),
            ],
          );
        },
      ),
    );

    if (saved == true) {
      await ApiService.updateFarm(
        Farm(
          name: nameCtrl.text.trim(),
          location: locCtrl.text.trim(),
          totalArea: double.tryParse(areaCtrl.text) ?? 0,
          soilType: soilType,
          specs: specsCtrl.text.trim(),
          waterSourceType: waterType,
          dailyWaterSupply: double.tryParse(supplyCtrl.text) ?? 0,
          containerCurrentLevel: double.tryParse(levelCtrl.text) ?? 0,
          containerRefillPeriod: refillPeriod,
          irrigationMethod: irrigationMethod.isEmpty ? null : irrigationMethod,
          pumpAvailableHours: waterType == 'pump' ? double.tryParse(pumpHours) : null,
        ),
      );
      await _loadData();
    }
  }

  Future<void> _openFieldDialog({FieldItem? existing}) async {
    if (_crops.isEmpty) return;
    final nameCtrl = TextEditingController(text: existing?.name ?? '');
    final areaCtrl = TextEditingController(text: existing?.area.toString() ?? '');
    final specsCtrl = TextEditingController(text: existing?.specs ?? '');
    String selectedCrop = existing?.cropType ?? _crops.first.key;
    String? plantingDate = existing?.plantingDate;

    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) {
          final cropInfo = _findCrop(selectedCrop);
          return AlertDialog(
            title: Text(existing == null ? 'إضافة حقل جديد' : 'تعديل الحقل'),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TextField(controller: nameCtrl, decoration: const InputDecoration(labelText: 'اسم الحقل')),
                  TextField(
                    controller: areaCtrl,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(labelText: 'مساحة الحقل (متر مربع)'),
                  ),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: selectedCrop,
                    decoration: const InputDecoration(labelText: 'نوع المحصول'),
                    items: _crops.map((c) => DropdownMenuItem(value: c.key, child: Text(c.name))).toList(),
                    onChanged: (v) => setDialogState(() => selectedCrop = v ?? _crops.first.key),
                  ),
                  Row(
                    children: [
                      Expanded(
                        child: TextButton.icon(
                          icon: const Icon(Icons.calendar_today),
                          label: Text('تاريخ الزراعة: ${plantingDate ?? 'اختياري'}'),
                          onPressed: () async {
                            final initial = DateTime.tryParse(plantingDate ?? '') ?? DateTime.now();
                            final selected = await showDatePicker(
                              context: ctx,
                              initialDate: initial,
                              firstDate: DateTime(initial.year < 1900 ? initial.year : 1900),
                              lastDate: DateTime(initial.year > 2100 ? initial.year : 2100, 12, 31),
                            );
                            if (!ctx.mounted || selected == null) return;
                            setDialogState(() => plantingDate = selected.toIso8601String().split('T').first);
                          },
                        ),
                      ),
                      if (plantingDate != null)
                        IconButton(
                          tooltip: 'مسح تاريخ الزراعة',
                          onPressed: () => setDialogState(() => plantingDate = null),
                          icon: const Icon(Icons.clear),
                        ),
                    ],
                  ),
                  if (cropInfo != null) ...[
                    const SizedBox(height: 10),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: Colors.teal.withValues(alpha: 0.08),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('دليل الفاو لمحصول ${cropInfo.name}',
                              style: const TextStyle(fontWeight: FontWeight.bold)),
                          const SizedBox(height: 4),
                          Text('الاحتياج المائي اليومي: ${cropInfo.dailyWaterMm} ملم/يوم (${cropInfo.dailyWaterMm} لتر لكل م²)'),
                          Text('عمر الدورة الزراعية: ${cropInfo.cycleDays} يوماً'),
                          Text('درجة الحرارة المناسبة: ${cropInfo.idealTempC}'),
                          Text('رطوبة التربة: ${cropInfo.soilMoistureNote}'),
                        ],
                      ),
                    ),
                  ],
                  const SizedBox(height: 8),
                  TextField(
                    controller: specsCtrl,
                    maxLines: 2,
                    decoration: const InputDecoration(labelText: 'ملاحظات الحقل'),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('إلغاء')),
              FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('حفظ')),
            ],
          );
        },
      ),
    );

    if (saved == true) {
      final name = nameCtrl.text.trim();
      final area = double.tryParse(areaCtrl.text) ?? 0;
      final specs = specsCtrl.text.trim();
      if (existing == null) {
        await ApiService.createField(
          name: name, cropType: selectedCrop, area: area, specs: specs, plantingDate: plantingDate,
        );
      } else {
        await ApiService.updateField(
          id: existing.id, name: name, cropType: selectedCrop, area: area, specs: specs, plantingDate: plantingDate,
        );
      }
      await _loadData();
    }
  }

  Future<void> _pickChatImage() async {
    try {
      const types = XTypeGroup(
        label: 'صور',
        extensions: ['jpg', 'jpeg', 'png', 'webp'],
        mimeTypes: ['image/jpeg', 'image/png', 'image/webp'],
        uniformTypeIdentifiers: ['public.jpeg', 'public.png', 'org.webmproject.webp'],
      );
      final file = await openFile(acceptedTypeGroups: [types]);
      if (file == null || !mounted || _chatLoading) return;
      if (await file.length() > 5 * 1024 * 1024) {
        throw Exception('حجم الصورة أكبر من خمسة ميغابايت');
      }
      final mime = switch (file.name.split('.').last.toLowerCase()) {
        'jpg' || 'jpeg' => 'image/jpeg',
        'png' => 'image/png',
        'webp' => 'image/webp',
        _ => throw Exception('اختر صورة بصيغة جي بي إي جي أو بي إن جي أو ويب بي'),
      };
      final bytes = await file.readAsBytes();
      if (!mounted || _chatLoading) return;
      setState(() {
        _chatImage = 'data:$mime;base64,${base64Encode(bytes)}';
        _chatImageName = file.name;
      });
    } catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error.toString())));
      }
    }
  }

  Future<void> _sendChat() async {
    final text = _chatCtrl.text.trim();
    final image = _chatImage;
    if ((text.isEmpty && image == null) || _chatLoading) return;
    final caption = [if (text.isNotEmpty) text, if (image != null) 'صورة مرفقة'].join('\n');
    setState(() {
      _chatExpanded = true;
      _chatMessages.add({'sender': 'أنت', 'text': caption});
      _chatCtrl.clear();
      _chatLoading = true;
    });
    try {
      final reply = await ApiService.sendChat(text, image: image, history: _chatHistory);
      if (!mounted) return;
      setState(() {
        _chatMessages.add({'sender': 'المنسق الرئيسي', 'text': reply});
        _chatHistory.addAll([
          {'role': 'user', 'content': caption},
          {'role': 'assistant', 'content': reply},
        ]);
        if (_chatHistory.length > 10) _chatHistory.removeRange(0, _chatHistory.length - 10);
        _chatImage = null;
        _chatImageName = null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _chatCtrl.text = text;
        _chatMessages.add({'sender': 'خطأ', 'text': 'تعذر إرسال الرسالة حاول مرة أخرى'});
      });
    } finally {
      if (mounted) setState(() => _chatLoading = false);
    }
  }

  Widget _infoChip(IconData icon, String label) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.16),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 15, color: Colors.white),
          const SizedBox(width: 6),
          Text(label, style: const TextStyle(color: Colors.white, fontSize: 12)),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text('خطأ: $_error'),
            const SizedBox(height: 8),
            ElevatedButton(onPressed: _loadData, child: const Text('إعادة المحاولة')),
          ],
        ),
      );
    }

    final farm = _farm!;
    final isContainer = farm.waterSourceType == 'container';

    return Stack(
      children: [
        ListView(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 88),
          children: [
            // بطاقة ملخص المزرعة الرئيسية (اضغط عليها لعرض الحقول)
            InkWell(
              borderRadius: BorderRadius.circular(20),
              onTap: () => setState(() => _showFields = !_showFields),
              child: Container(
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [Color(0xFF00796B), Color(0xFF0097A7)],
                    begin: Alignment.topRight,
                    end: Alignment.bottomLeft,
                  ),
                  borderRadius: BorderRadius.circular(20),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.teal.withValues(alpha: 0.25),
                      blurRadius: 12,
                      offset: const Offset(0, 6),
                    ),
                  ],
                ),
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.agriculture, color: Colors.white, size: 28),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            farm.name,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 20,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                        IconButton(
                          onPressed: _openFarmDialog,
                          icon: const Icon(Icons.settings, color: Colors.white),
                          tooltip: 'إعدادات المزرعة',
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _infoChip(Icons.location_on, farm.location.isEmpty ? 'الموقع غير محدد' : farm.location),
                        _infoChip(Icons.square_foot, '${farm.totalArea} م²'),
                        if (farm.soilType.isNotEmpty) _infoChip(Icons.terrain, 'التربة: ${farm.soilType}'),
                        _infoChip(Icons.grid_view, '${_fields.length} حقول'),
                        if (isContainer) ...[
                          _infoChip(Icons.water_drop, 'الخزان: ${farm.containerCurrentLevel} / ${farm.dailyWaterSupply} لتر'),
                          _infoChip(Icons.schedule, 'الملء: ${_refillLabel(farm.containerRefillPeriod)}'),
                        ] else
                          _infoChip(Icons.speed, 'مضخة: ${farm.dailyWaterSupply} لتر/ساعة'),
                      ],
                    ),
                    if (farm.specs.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Text(farm.specs, style: TextStyle(color: Colors.white.withValues(alpha: 0.9))),
                    ],
                    const SizedBox(height: 14),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Text(
                          _showFields ? 'إخفاء الحقول' : 'اضغط لعرض الحقول (${_fields.length})',
                          style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(width: 6),
                        Icon(
                          _showFields ? Icons.keyboard_arrow_up : Icons.keyboard_arrow_down,
                          color: Colors.white,
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),

            // الحقول المتداخلة تظهر عند الضغط على بطاقة المزرعة
            if (_showFields) ...[
              const SizedBox(height: 16),
              Row(
                children: [
                  Text('حقول المزرعة', style: Theme.of(context).textTheme.titleMedium),
                  const Spacer(),
                  FilledButton.icon(
                    onPressed: () => _openFieldDialog(),
                    icon: const Icon(Icons.add),
                    label: const Text('إضافة حقل'),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              if (_fields.isEmpty)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Text('لا توجد حقول بعد. اضغط على "إضافة حقل" لإضافة أول حقل.'),
                  ),
                ),
              ..._fields.map((f) {
                final crop = _findCrop(f.cropType);
                return Card(
                  elevation: 2,
                  margin: const EdgeInsets.only(bottom: 10),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            CircleAvatar(
                              backgroundColor: Colors.teal.withValues(alpha: 0.12),
                              child: const Icon(Icons.eco, color: Color(0xFF00796B)),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(f.name, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                  Text('${crop?.name ?? f.cropType} • ${f.area} م²',
                                      style: TextStyle(color: Colors.grey.shade700)),
                                ],
                              ),
                            ),
                            IconButton(
                              icon: const Icon(Icons.edit_outlined),
                              onPressed: () => _openFieldDialog(existing: f),
                            ),
                            IconButton(
                              icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
                              onPressed: () async {
                                await ApiService.deleteField(f.id);
                                await _loadData();
                              },
                            ),
                          ],
                        ),
                        if (crop != null) ...[
                          const SizedBox(height: 8),
                          Text(crop.summary, style: const TextStyle(fontSize: 13)),
                        ],
                        if (f.specs.isNotEmpty) ...[
                          const SizedBox(height: 4),
                          Text('ملاحظات: ${f.specs}', style: TextStyle(fontSize: 12, color: Colors.grey.shade700)),
                        ],
                      ],
                    ),
                  ),
                );
              }),
            ],
          ],
        ),

        // زر المساعد العائم عند الطي
        if (!_chatExpanded)
          Positioned(
            left: 16,
            bottom: 16,
            child: FloatingActionButton.extended(
              onPressed: () => setState(() => _chatExpanded = true),
              backgroundColor: const Color(0xFF00796B),
              foregroundColor: Colors.white,
              icon: const Icon(Icons.chat_bubble_outline),
              label: const Text('المساعد الزراعي'),
            ),
          ),

        // نافذة المحادثة بملء المساحة عند التوسيع مع زر الطي
        if (_chatExpanded)
          Positioned.fill(
            child: Material(
              color: Theme.of(context).colorScheme.surface,
              child: Column(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                    decoration: BoxDecoration(
                      color: const Color(0xFF00796B),
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withValues(alpha: 0.1),
                          blurRadius: 6,
                        ),
                      ],
                    ),
                    child: Row(
                      children: [
                        const Icon(Icons.chat_bubble_outline, color: Colors.white),
                        const SizedBox(width: 10),
                        const Expanded(
                          child: Text(
                            'المساعد الزراعي (المنسق الرئيسي)',
                            style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 16),
                          ),
                        ),
                        TextButton.icon(
                          onPressed: () => setState(() => _chatExpanded = false),
                          style: TextButton.styleFrom(foregroundColor: Colors.white),
                          icon: const Icon(Icons.close_fullscreen, size: 18),
                          label: const Text('تصغير'),
                        ),
                      ],
                    ),
                  ),
                  Expanded(
                    child: _chatMessages.isEmpty
                        ? const Center(
                            child: Padding(
                              padding: EdgeInsets.all(24),
                              child: Text(
                                'مرحباً بك في مساعد Optimus Aqua.\nاسأل عن أي يوم أو تقرير سابق أو كمية المياه المطلوبة لحقولك.',
                                textAlign: TextAlign.center,
                              ),
                            ),
                          )
                        : ListView.builder(
                            padding: const EdgeInsets.all(14),
                            itemCount: _chatMessages.length,
                            itemBuilder: (_, i) {
                              final m = _chatMessages[i];
                              final isUser = m['sender'] == 'أنت';
                              return Align(
                                alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                                child: Container(
                                  margin: const EdgeInsets.symmetric(vertical: 5),
                                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                                  decoration: BoxDecoration(
                                    color: isUser
                                        ? const Color(0xFF00796B).withValues(alpha: 0.14)
                                        : Colors.grey.shade100,
                                    borderRadius: BorderRadius.circular(14),
                                    border: Border.all(color: Colors.grey.shade300),
                                  ),
                                  child: Text('${m['sender']}: ${m['text']}'),
                                ),
                              );
                            },
                          ),
                  ),
                  if (_chatImageName != null)
                    InputChip(
                      label: Text(_chatImageName!, overflow: TextOverflow.ellipsis),
                      onDeleted: _chatLoading ? null : () => setState(() {
                        _chatImage = null;
                        _chatImageName = null;
                      }),
                    ),
                  Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Theme.of(context).colorScheme.surfaceContainerLow,
                      border: Border(top: BorderSide(color: Theme.of(context).dividerColor)),
                    ),
                    child: Row(
                      children: [
                        IconButton(
                          onPressed: _chatLoading ? null : _pickChatImage,
                          icon: const Icon(Icons.attach_file),
                          tooltip: 'إرفاق صورة',
                        ),
                        Expanded(
                          child: TextField(
                            controller: _chatCtrl,
                            onSubmitted: (_) => _sendChat(),
                            decoration: const InputDecoration(
                              hintText: 'اكتب سؤالك هنا...',
                              isDense: true,
                              border: OutlineInputBorder(),
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        FilledButton(
                          onPressed: _chatLoading ? null : _sendChat,
                          child: _chatLoading
                              ? const SizedBox(
                                  width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Text('إرسال'),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}
