import json

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views import View

from main.models import Sale, SaleItem, Product


class StartScanView(View):
    def get(self, request):
        return render(request, "before_scan.html")

    def post(self, request):
        sale_id = request.POST.get("sale_id", "").strip()
        if not sale_id.isdigit():
            messages.error(request, "sale_id to'g'ri kiritilmadi!")
            return redirect("start-scan")
        if not Sale.objects.filter(id=sale_id, status='open').exists():
            messages.error(request, 'bunday id ga mos sotuv topilmadi!')
            return redirect('start-scan')
        return redirect("scan", sale_id=int(sale_id))


class ScanView(View):
    template_name = "scan.html"

    def get(self, request, sale_id):
        """Skaner sahifasini ko'rsatadi."""
        if not Sale.objects.filter(id=sale_id, status="open").exists():
            messages.error(request, "bunday id ga mos sotuv topilmadi!")
            return redirect("start-scan")
        return render(request, self.template_name, {"sale_id": sale_id})

    def post(self, request, sale_id):
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"ok": False, "error": "Noto'g'ri so'rov"}, status=400)

        sale = Sale.objects.filter(id=sale_id, status="open").first()
        if not sale:
            return JsonResponse({"ok": False, "error": "Bunday id ga mos sotuv topilmadi"}, status=404)

        code = str(data.get("bar_code", "")).strip()
        if not code:
            return JsonResponse({"ok": False, "error": "Bar code yuborilmadi"}, status=400)

        product = Product.objects.select_related("unit").filter(bar_code=code).first()
        if not product:
            return JsonResponse({"ok": False, "error": f"Mos mahsulot topilmadi: {code}"}, status=404)

        action = data.get("action", "save")

        # 1) Skanerlangan kod bo'yicha mahsulot ma'lumotini qaytarish
        if action == "lookup":
            return JsonResponse({
                "ok": True,
                "product": {
                    "name": product.name,
                    "brand": product.brand or "",
                    "unit": product.unit.name if product.unit else "",
                    "amount": product.amount,
                },
            })

        # 2) Miqdor bilan saqlash
        try:
            amount = float(str(data.get("amount", "")).replace(",", "."))
        except ValueError:
            return JsonResponse({"ok": False, "error": "Miqdor noto'g'ri"}, status=400)
        if amount <= 0:
            return JsonResponse({"ok": False, "error": "Miqdor 0 dan katta bo'lishi kerak"}, status=400)

        item = SaleItem.objects.filter(sale=sale, product=product).first()
        if item:
            item.amount += amount
            item.save()
        else:
            SaleItem.objects.create(sale=sale, product=product, amount=amount)

        return JsonResponse({"ok": True})