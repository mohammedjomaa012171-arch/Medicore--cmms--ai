# تشغيل MediCore AI محلياً على Windows (دون اشتراك)

## ما الذي يفعله هذا المسار؟

عند كتابة `@medicore-ai` أو `/medicore` في قضية GitHub، يستقبل Windows self-hosted runner التعليق ويرسله إلى نموذج Ollama المحلي على نفس الجهاز. لا يستخدم هذا المسار GitHub Models أو Azure OpenAI أو مفتاح API أو استدلالاً سحابياً.

**حدود مهمة:** هذا إصدار محادثة وتخطيط فقط. لا يقرأ ملفات المستودع تلقائياً، ولا يعدّل الكود، ولا ينشئ commits أو Pull Requests. لا تضع بيانات مرضى أو أسراراً في القضايا أو التعليقات.

## المتطلبات

- جهاز Windows 10/11 يعمل عند استخدام MediCore AI.
- اتصال إنترنت أول مرة لتنزيل Ollama والنموذج وتشغيل GitHub Actions runner.
- صلاحية إعداد self-hosted runner للمستودع.

## الإعداد مرة واحدة

1. ثبّت Ollama for Windows من الموقع الرسمي: https://ollama.com/download
2. افتح PowerShell وشغّل:

   ```powershell
   ollama pull qwen2.5:3b
   ollama run qwen2.5:3b
   ```

   بعد التأكد من أن النموذج يعمل، اخرج من جلسة المحادثة. اترك Ollama يعمل في الخلفية.

3. تحقق من واجهة Ollama المحلية:

   ```powershell
   Invoke-RestMethod http://127.0.0.1:11434/api/tags
   ```

   يجب أن يظهر `qwen2.5:3b` ضمن النماذج المثبتة.

4. من المستودع افتح **Settings → Actions → Runners → New self-hosted runner**، واختر Windows و x64. اتبع تعليمات GitHub الرسمية لتنزيل runner وتهيئته. أضف label إضافياً بالاسم الدقيق:

   `medicore-local-ai`

   وثائق GitHub: https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/adding-self-hosted-runners

5. شغّل runner على نفس جهاز Windows الذي يعمل عليه Ollama، وبحساب Windows نفسه الذي يستطيع الوصول إلى خدمة Ollama. ابدأه باستخدام `run.cmd` أثناء الاختبار الأولي، واترك نافذة التشغيل مفتوحة. لا تستخدم جهازاً عاماً أو مشتركاً لهذا الغرض.

6. تأكد أن runner ظاهر كـ **Idle** في إعدادات المستودع، ثم اكتب تعليقاً في Issue يتضمن:

   `@medicore-ai اشرح لي وظيفة النظام وحدودك الحالية.`

## استكشاف الأخطاء

- **الـ workflow يبقى Queued:** لا يوجد runner متصل يحمل labels المطلوبة `self-hosted`, `Windows`, `X64`, `medicore-local-ai`.
- **رسالة Ollama غير جاهز:** تأكد من تشغيل Ollama وأن `http://127.0.0.1:11434/api/tags` يستجيب وأن النموذج مثبت.
- **بطء أو انتهاء المهلة:** أغلق التطبيقات الثقيلة أو استخدم جهازاً بذاكرة أكبر. لا تحوّل المسار إلى API سحابي مدفوع.
- **لا تضع أي token أو كلمة مرور في ملف workflow أو issue أو سجل Actions.

## الأمن

- صلاحيات workflow مقتصرة على `issues: write` ولا تمنح `contents: write`.
- التعليقات المقبولة محصورة في OWNER وMEMBER وCOLLABORATOR.
- لا تشغّل runner على جهاز يحوي بيانات حساسة أو صلاحيات إدارية أوسع من اللازم.
- تعامل مع كل مخرجات النموذج على أنها اقتراحات غير موثوقة وتحتاج مراجعة بشرية.
- هذا الإعداد لا يجعل MediCore AI وكيلاً برمجياً مستقلاً ولا يمنحه صلاحية تعديل المستودع.