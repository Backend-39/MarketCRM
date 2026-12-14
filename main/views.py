from django.shortcuts import render, redirect
from .models import *
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.db.models import ExpressionWrapper, F, FloatField
from django.http import JsonResponse

from .functions import send_sms


USE_SEND_SMS = True

class CoverView(View):
    def get(self, request):
        return render(request, 'cover.html')

class ForClientsView(View):
    def get(self, request):
        branchs = Branch.objects.all()
        context = {
            'branchs': branchs
        }
        return render(request, 'for_clients.html', context)
    def post(self, request):
        data = request.POST
        post_type = data.get('type')
        branchs = Branch.objects.all()
        context = {
            'branchs': branchs
        }
        if post_type == 'msg':
            section = data.get('section')
            msg_type = data.get('msg_type')
            text = data.get('text')
            branch = None
            if section or section != 'umumiy':
                branch = Branch.objects.filter(id=int(section)).first()

            ClientMsg.objects.create(
                branch = branch,
                type = msg_type,
                msg = text
            )
            messages.success(request, f"{'Shikoyat' if msg_type=='suggestion' else 'Taklif'}ingiz qabul qilindi, tez orada ko'rib chiqamiz.")
            
        elif post_type == 'order':
            product_name = data.get('product_name')
            brand = data.get('brand')
            phone_number = data.get('phone')

            ClientOrder.objects.create(
                product_name = product_name,
                product_brand = brand,
                client_number = phone_number
            )
            messages.success(request, "Buyurtmangiz qabul qilindi.")

        elif post_type == 'check_debt':
            client_id = int(data.get('client_id'))
            phone_number = data.get('phone_number')
            context['client_id'] = client_id
            context['phone_number'] = phone_number

            client = Client.objects.filter(
                user_id = client_id,
                phone_number = phone_number
            ).first()

            if not client:
                messages.error(request, "Bunday mijoz topilmadi!")
            else:
                context['show_debt'] = True
                context['client_debt'] = client.debt
                context['target_id'] = 'debt'

        return render(request, 'for_clients.html', context)


class SectionsView(LoginRequiredMixin,View):
    def get(self, request):
        return render(request, 'sections.html')


class ProductsView(LoginRequiredMixin,View):
    def get(self, request):
        user = request.user
        products = Product.objects.filter(branch = user.branch).annotate(
            product_value = ExpressionWrapper(
                F('amount') * F('price'),
                output_field=FloatField()
            )
        ).order_by('-product_value')
        units = Unit.objects.all()
        context = {
            'products': products,
            'units': units
        }
        return render(request, 'products.html', context) 

    def post(self, request):
        data = request.POST
        user = request.user
        branch = user.branch
        try:
            Product.objects.create(
                name = data.get('pr_name'),
                brand = data.get('pr_brand'),
                price = float(data.get('pr_price')),
                unit = Unit.objects.get(id = int(data.get('unit_id'))),
                branch = branch
            )
        except:
            messages.error(request,"⚠️ Mahsulot qo'shishda xatolik yuz berdi!!!")
        else:
            messages.success(request, "Mahsulot muvaffaqqiyatli qo'shildi ✅")
        
        return self.get(request)


class SaveProductBarCodeView(LoginRequiredMixin, View):
    def get(self, request, id):
        product = get_object_or_404(Product, id=id)
        if product.branch != request.user.branch:
            messages.warning(request, "Bu mahsulotni sizning bo'limingizga tegishli emas!")
            return redirect('products')
        product.save_bar_code_img()
        return redirect('products')

class OpenProductBarCodeView(LoginRequiredMixin, View):
    def get(self, request, id):
        product = get_object_or_404(Product, id=id)
        if product.branch != request.user.branch:
            messages.warning(request, "Bu mahsulotni sizning bo'limingizga tegishli emas!")
            return redirect('products')
        product.open_bar_code_img()
        return redirect('products')

    
class EditProductView(LoginRequiredMixin, View):
    def get_object(self, request, id):
        product = get_object_or_404(Product, id=id)
        if product.branch != request.user.branch:
            messages.warning(request, "Bu mahsulotni sizning bo'limingizga tegishli emas!")
            return None
        else:
            return product

    def get(self, request, id):
        product = self.get_object(request,id)
        units = Unit.objects.all()

        if product is None:
            return redirect('products')
        else:
            context = {
                'product': product,
                'units': units
            }
            return render(request, 'product-update.html', context)
        
    def post(self, request, id):
        product = self.get_object(request, id)

        if product:
            data = request.POST
            product.name = data.get('name')
            product.brand = data.get('brand_name')
            product.price = float(data.get('price'))
            product.amount = float(data.get('amount'))
            product.unit = Unit.objects.get(id=int(data.get('unit_id')))
            try:
                product.save()
            except:
                messages.error(request, f"Mahsulotni yangilashda xatolik yuz berdi, mahsulot xususiyatlariga noto'g'ri qiymatlar kiritilgan bo'lishi mumkin. ID:{product.id}")
            messages.info(request, f"Yangilanishlar saqlandi. Mahsulot ID:{product.id}")
        
        return redirect('products')

    
class DeleteProductConfirmView(LoginRequiredMixin, View):
    def get(self, request, id):
        product = Product.objects.get(id=id)

        if product.branch != request.user.branch:
            messages.warning(request, "Bu mahsulotni sizning bo'limingizga tegishli emas!")
            return redirect('products')
        else:
            context = {
                'product': product
            }
            return render(request, 'delete-product.html', context)

class DeleteProductView(LoginRequiredMixin, View):
    def get(self, request, id):
        product = Product.objects.get(id=id)
        if product.branch != request.user.branch:
            messages.warning(request, "Bu mahsulotni sizning bo'limingizga tegishli emas!")
        else:
            messages.info(request, f"Mahsulot o'chirildi. ID:{product.id}")
            product.delete()
        return redirect('products')
    

class ImportProductView(LoginRequiredMixin, View):
    def get(self, request):
        user = request.user
        products = Product.objects.filter(branch = user.branch).annotate(
            product_value = ExpressionWrapper(
                F('amount') * F('price'),
                output_field=FloatField()
            )
        ).order_by('-product_value')
        context = {
            'products': products
        }
        return render(request, 'import-product.html', context)
    def post(self, request):
        data = request.POST
        user = request.user

        errors = []
        try:
            product = Product.objects.get(id = int(data.get('product_id')))
        except Product.DoesNotExist:
            errors.append("Bunday mahsulot topilmadi!")

        try:
            amount = float(data.get('amount'))
        except:
            errors.append("Mahsulotning 'miqdor' xususiyatiga faqat sonlarni (5, 23, 5.3, 20.9, ...) kiritishingiz mumkin!")
        else:
            if amount<0:
                errors.append("Miqdor 'darchasi' kamida 1 qiymatni qabul qiladi!")

        try:
            buy_price = float(data.get('buy_price'))
        except:
            errors.append("Mahsulotning kelgan narxi uchun faqat sonlarni (5, 23, 5.3, 20.9, ...) kiritishingiz shart!")
        else:
            if amount<0:
                errors.append("Mahsulotning kelgan narxi kamida 1 qiymatni qabul qiladi!")

        try:
            sell_price = float(data.get('sell_price') if data.get('sell_price') else product.price)
        except:
            errors.append("Mahsulotning sotilish narxi uchun faqat sonlarni (5, 23, 5.3, 20.9, ...) kiritishingiz shart!")

        description = data.get('description')
        branch = user.branch

        if not errors:
            try:
                ImportProduct.objects.create(
                    product = product,
                    amount = amount,
                    buy_price = buy_price,
                    sell_price = sell_price,
                    description = description,
                    user = user,
                    branch = branch
                )
            except:
                messages.error(request,"Mahsulot qabul qilishda xatolik yuz berdi!")

            product.amount += amount
            if sell_price != product.price:
                product.price = sell_price
            
            product.save()
            messages.success(request,"Amaliyot muvaffaqqiyatli bajarildi!")
        else:
            for error in errors:
                messages.error(request, error)
        return redirect('import-product')


class ImportProductHistoryView(LoginRequiredMixin, View):
    def get(self, request):
        branch = request.user.branch
        ImportProducts = ImportProduct.objects.filter(branch=branch).order_by("-id")
        filter_products = Product.objects.filter(importproduct__isnull=False, branch=branch).distinct()

        filter_product_id = request.GET.get('filter_product_id')
        if filter_product_id and filter_product_id!='all':
            filter_product_id = int(filter_product_id)
            ImportProducts = ImportProducts.filter(product=Product.objects.get(id=filter_product_id))
        
        context = {
            'ImportProducts': ImportProducts,
            'filter_products': filter_products,
            'filter_product_id': filter_product_id
        }
        return render(request, 'import-product-history.html', context)
    
class DeleteImportProductConfirmView(LoginRequiredMixin, View):
    def get(self, request, id):
        product = ImportProduct.objects.get(id=id)
        if product.user == request.user:
            context = {
                'product': product
            }
            return render(request, 'import-product-delete.html', context)
        else:
            messages.error(request,"Faqat o'zingiz qo'shgan mahsulotlar qabul qilish tarixini o'chira olasiz!")
            return redirect('import-product-history')
    
class DeleteImportProductView(LoginRequiredMixin, View):
    def get(self, request, id):
        product = ImportProduct.objects.get(id=id)
        if product.user == request.user:
            product.delete()
            messages.warning(request, f"Mahsulot qabul qilish tarixi o'chirildi! ID: {id}")
        else:
            messages.error(request, "Faqat o'zingiz qo'shgan mahsulotlar qabul qilish tarixini o'chira olasiz!")
        return redirect('import-product-history')

class CancelImportProductView(LoginRequiredMixin, View):
    def get(self, request, id):
        import_product = ImportProduct.objects.get(id=id)
        if import_product.user == request.user:
            product = import_product.product
            if product.amount < import_product.amount:
                messages.warning(request, f"Mahsulot qabul qilish tarixini bekor qilish imkonsiz, omborda yetarli mahsulot mavjud emas! ID: {id}")
            else:
                product.amount -= import_product.amount
                product.save()
                import_product.delete()
                messages.success(request, f"Mahsulot qabul qilish tarixi bekor qilindi va qaydlardan o'chirildi! ID: {id}")
        else:
            messages.error(request, "Faqat o'zingiz qo'shgan mahsulotlar qabul qilish tarixini bekor qila olasiz!")
        return redirect('import-product-history')

    
class ClientsView(LoginRequiredMixin, View):
    def get(self, request):
        clients = Client.objects.exclude(name='Default Client').order_by('-debt')

        context = {
            'clients': clients
        }

        return render(request, 'clients.html', context)
    def post(self, request):
        data = request.POST
        name = data.get('client_name', '').strip()
        shop_name = data.get('client_shop', '').strip()
        phone_number = data.get('client_phone', '').strip()
        address = data.get('client_address', '').strip()
        debt = data.get('client_debt', '').strip()
        if not debt:
            debt = 0

        if not all([name,phone_number,address]):
            messages.error(request, "Mijozning ismi, telefon raqami va manzili kiritilishi shart!")
        else:
            try:
                debt=float(debt)
            except:
                messages.error(request, "Qarz qiymati butun va kasr sonlardan iborat bo'lishi shart!")
            else:
                if debt<0:
                    messages.error(request, "Qarz qiymati eng kamida 0 qiymatni qabul qiladi!")
                else:
                    try:
                        client = Client.objects.create(
                            name = name,
                            shop_name = shop_name,
                            phone_number = phone_number,
                            address = address,
                            debt = debt
                        )
                    except:
                        messages.error(request, "Mijoz ma'lumotlarini saqlashda xatolik yuzaga keldi!")
                    else:
                        messages.success(request, "Mijoz ma'lumotlari muvaffaqqiyatli saqlandi!")
        
        return redirect('clients')
        
class ClientInfoView(LoginRequiredMixin, View):
    def get(self, request, id):
        client = Client.objects.filter(
            id = id
        ).first()
        if not client:
            messages.error(request, "Bunday client mavjud emas yoki sizning bo'limingizdan ro'yhatdan o'tmagan!")
            return redirect('clients')
        sales = Sale.objects.filter(
            client = client, status='finished'
        ).order_by('-created_at')
        debts = PayDebt.objects.filter(
            client = client
        ).order_by('-created_at')
        context = {
            'client': client,
            'sales': sales,
            'debts': debts
        }
        return render(request, 'client-info.html', context)
    
class DeleteClientConfirmView(LoginRequiredMixin, View):
    def get(self, request, id):
        client = Client.objects.filter(
            id = id
        ).first()
        if not client:
            messages.error(request, "Bunday mijoz mavjud emas yoki sizning bo'limingizga tegishli emas!")
            return redirect('clients')
        else:
            context = {'client': client}
            return render(request, 'delete-client.html', context)
        
class DeleteClientView(LoginRequiredMixin, View):
    def get(self, request, id):
        client = Client.objects.filter(
            id = id
        ).first()
        if not client:
            messages.error(request, f"Bunday mijoz mavjud emas yoki sizning bo'limingizga tegishli emas! ID: {id}")
        else:
            try:
                PayDebt.objects.get(client=client).delete()
            except:
                pass
            client.delete()
            messages.success(request, f"Mijoz hisobi va hamyoni bazadan o'chirildi! ID: {id}")

        return redirect('clients')
    
class EditClientView(LoginRequiredMixin, View):
    def get_client(self, request, id):
        client = Client.objects.filter(
            id = id
        ).first()
        if not client:
            messages.error(request, f"Bunday mijoz mavjud emas! ID: {id}")
            return None
        return client

    def get(self, request, id):
        client = self.get_client(request, id)
        if client:
            context = {'client': client}
            return render(request, 'edit-client.html', context)
        return redirect('clients')
    
    def post(self, request, id):
        data = request.POST
        client = self.get_client(request, id)

        if client:
            client.name = data.get('client_name', client.name).strip()
            client.shop_name = data.get('client_shop', client.shop_name).strip()
            client.phone_number = data.get('client_phone', client.phone_number).strip()
            client.address = data.get('client_address', client.address).strip()
            debt = data.get('client_debt','0').strip()
            try:
                debt = float(debt)
            except:
                messages.error(request, "Qarz qiymati butun va kasr sonlardan iborat bo'lishi shart!")
                return redirect('edit-client', id=id)
            else:
                if debt<0:
                    messages.error(request, "Qarz qiymati eng kamida 0 qiymatni qabul qiladi!")
                    return redirect('edit-client', id=id)
                
                else:
                    client.debt = debt
            try:
                client.save()
            except:
                messages.error(request, "Mijoz ma'lumotlarin saqlashda xatolik sodir bo'ldi")
            else:
                messages.success(request, "Mijoz ma'lumotlari muvaffaqqiyatli o'zgartirildi!")
        
        return redirect('clients')


def get_float_value(str_v, name:str, request):
    try:
        float_v = float(str_v)
    except:
        messages.error(request,f"{name.capitalize()} ustuni faqat butun va kasr sonlarni qabul qiladi!")
        return None
    else:
        return float_v

class SalesView(LoginRequiredMixin,View):
    def get(self, request):
        sales = Sale.objects.filter(branch = request.user.branch, user = request.user, status='finished').order_by('-id')

        filter_date = request.GET.get('filter_date')
        filter_client_id = request.GET.get('filter_client_id')

        if filter_date:
            sales = sales.filter(created_at__date=filter_date)

        if filter_client_id:
            filter_client_id = int(filter_client_id)
            if filter_client_id == 1:
                client = Client.objects.get(name='Default Client')
                sales = sales.filter(client=client)
            else:
                sales = sales.filter(client__user_id=filter_client_id)

        context = {
            'sales': sales,
            'filter_date': filter_date,
            'filter_client_id': filter_client_id
        }
        return render(request, 'sales_history.html', context)


class SaleInfoView(LoginRequiredMixin, View):
    def get(self, request, id):
        sale = Sale.objects.filter(id=id, user=request.user, status='finished').first()
        if not sale:
            messages.error(request, "Sotuv topilmadi!")
            return redirect('sales')
        context = {
            'sale': sale
        }
        return render(request, 'sale-info.html', context)


class StartSaleView(LoginRequiredMixin, View):
    def get(self, request):
        active_sales = Sale.objects.filter(
            status='open',
            user=request.user
        )
        context = {
            'active_sales': active_sales
        }
        return render(request, 'start_sale.html', context)
    def post(self, request):
        client_id = request.POST.get('client_id')
        default_user = request.POST.get('default_user')
        if default_user == 'on':
            client = Client.objects.get(name = 'Default Client')
        else:
            if not client_id:
                messages.error(request, 'client_id kiritilmadi!')
                self.get(request)
            client_id = int(client_id)
            client = Client.objects.filter(user_id=client_id).first()
            if not client:
                messages.error(request, 'client topilmadi!')
                self.get(request)

        sale = Sale.objects.create(
            client = client,
            user = request.user,
            branch = request.user.branch
        )

        return redirect('sale', id=sale.id)


class SaleView(LoginRequiredMixin, View):
    def get(self, request, id):
        sale = Sale.objects.filter(id=id, status='open', user=request.user).first()  
        if not sale:
            messages.error(request, f'ID ga mos sotuv topilmadi. (ID={id})')
            return redirect('start-sale')
        context = {
            'sale': sale
        }
        return render(request, 'sale.html', context)
    def post(self, request, id):
        paid_price = request.POST.get('paid_price')
        description = request.POST.get('description')

        sale = Sale.objects.filter(id=id, status='open', user=request.user).first()  
        total_price = sale.get_total_price

        if not paid_price:
            messages.error(request, "To'langan summa kiritilmagan!")
            return redirect('sale', id=id)
        paid_price = paid_price.replace(',','.')
        paid_price = float(paid_price)

        if paid_price > total_price:
            messages.error(request, "To'langan summa to'lanishi kerak bo'lgan summadan ko'p.")
            return redirect('sale', id=id)

        if paid_price < 0:
            messages.error(request, "Manfiy kiritish mumkin emas.")
            return redirect('sale', id=id)

        debt = total_price - paid_price

        if debt > 0 and sale.client.name == 'Default Client':
            messages.error(request, "Ushbu userga qarzga olish mumkin emas!")
            return redirect('sale', id=id)

        
        sale_items = sale.sale_items.all()
        errors = []
        for item in sale_items:
            product = item.product
            if product.amount < item.amount:
                errors.append(f"Sotuv uchun omborda yetarlicha {product.name}|{product.brand} mavjud emas!")
        if errors:
            for e in errors:
                messages.error(request, e)
            return redirect('sale', id=id)
        sale.total_price = total_price
        sale.paid_price = paid_price
        sale.debt_price = debt
        sale.description = description
        sale.status = 'finished'
        sale.save()
        sale_items = sale.sale_items.all()
        for item in sale_items:
            product = item.product
            product.amount -= item.amount
            product.save()

        if debt > 0:
            client = sale.client
            client.debt += debt
            client.save()
            PayDebt.objects.create(
                client=client,
                amount=debt,
                description='+',
                user=request.user,
                branch=request.user.branch
            )
        return redirect('start-sale')
        

class CancelSaleView(LoginRequiredMixin, View):
    def get(self, request, id):
        sale = Sale.objects.filter(id=id, status='open', user=request.user).first()  
        if not sale:
            messages.error(request, f'ID ga mos sotuv topilmadi. (ID={id})')
            return redirect('start-sale')
        sale.delete()
        return redirect('start-sale')

class RemoveSaleItem(LoginRequiredMixin, View):
    def get(self, request, id):
        item_id = request.GET.get('item_id')
        if not item_id:
            return redirect('sale', id=id)
        item_id = int(item_id)
        sale = Sale.objects.filter(id=id, user=request.user).first()
        if not sale:
            messages.error(request, 'bunday sotuv mavjud emas.')
            return redirect('start-sale')
        item = sale.sale_items.filter(id=item_id).first()
        item.delete()
        return redirect('sale', id=id)



class DebtRepaymentSearchClientView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'search_client.html')
    def post(self, request):
        client_id = request.POST.get('client_id')
        if not client_id or client_id == '0':
            messages.error(request, "client id noto'g'ri kiritildi!")
            return redirect('debt-repayment')
        try:
            client_id = int(client_id)
        except:
            messages.error(request, "Mijoz kiritishda xatolik!!!")
            return redirect('dept-repayment')

        if not Client.objects.filter(user_id=client_id).exists():
            messages.error(request, "Mijoz topilmadi!")
            return self.get(request)


        return redirect('debt-repayment', client_id=client_id)



class DebtRepaymentView(LoginRequiredMixin, View):
    def get(self, request, client_id):
        client = Client.objects.filter(user_id=client_id).first()
        if not client:
            messages.error(request, "Mijoz topilmadi!")
            return redirect('search-client')
        context = {
            'client': client
        }
        return render(request, "debt_repayment.html", context)
    
    def post(self, request, client_id):
        data = request.POST
        client = Client.objects.filter(user_id=client_id).first()
        if not client:
            messages.error(request, "Mijoz kiritishda xatolik!!!")
            return redirect('dept-repayment')
        amount = data.get('amount')
        try:
            amount = float(amount)
        except:
            messages.error(request, "Summa kiritishda xatolik!!!")
            return redirect('dept-repayment', client_id=client_id)
        if amount <= 0:
            messages.error(request, "Summa uchun 0 dan katta qiymat kiritilishi shart!!!")
            return redirect('debt-repayment', client_id=client_id)
        
        if client.debt==0:
            messages.warning(request, "Mijozning qarzi yo'q!")
            return redirect('debt-repayment', client_id=client_id)

        if amount > client.debt:
            messages.error(request, "Kiritilgan summa miqdori qarzdan katta bo'lishi mumkin emas!")
        
        client.debt = client.debt-amount
        
        messages.success(request, "Qarz so'ndirish amaliyoti muvaffaqqiyatli amalga oshirildi!")
        client.save()

        PayDebt.objects.create(
            client = client,
            amount = amount,
            description = '-',
            user = request.user,
            branch = request.user.branch
        )

        return redirect('debt-repayment', client_id=client_id)

class DebtReminderSmsView(LoginRequiredMixin, View):
    def get(self, request, client_id):
        client = Client.objects.filter(id = client_id).first()
        if not client:
            messages.error(request, 'Client topilmadi!')
            return redirect('clients')

        if USE_SEND_SMS:
            msg = f"Assalomu alaykum qadrli, {client.name}."
            msg += f"\nSizning Barokat marketdan qarzingiz: {client.debt} so'm."
            msg += f"\nQarzlaringizni vaqtida to'lashingizni so'raymiz."
            msg += f"\n\nXurmat bilan Barokat market, {request.user.branch.name}"

            r = send_sms(
                phone=client.phone_number,
                msg = msg
            )

            if r == 201:
                messages.success(request, "Xabar yuborildi!")
            else:
                messages.error(request, f"Xabar yuborilmadi, status_code: {r}")

            
        else:
            messages.info(request, "SMS yuborish xizmati yoqilmagan!")

        return redirect('clients')


