from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file
from functools import wraps
from database import db
from datetime import datetime, timedelta
import calendar
import io
import base64
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
import os

app = Flask(__name__)
app.secret_key = 'keuangan-app-secret-key-2024'
app.config['JSON_AS_ASCII'] = False

# Login decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = db.verify_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['nama_lengkap'] = user['nama_lengkap']
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau password salah!', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        nama_lengkap = request.form.get('nama_lengkap')
        
        if db.create_user(username, password, nama_lengkap):
            flash('Akun berhasil dibuat! Silakan login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Username sudah digunakan!', 'error')
    
    return render_template('login.html', register=True)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user_id = session['user_id']
    now = datetime.now()
    
    # Ringkasan bulan ini
    ringkasan = db.get_ringkasan_bulanan(user_id, now.month, now.year)
    
    # Dompet
    dompet = db.get_dompet(user_id)
    total_saldo = sum(d['saldo'] for d in dompet)
    
    # Transaksi terbaru
    transaksi_terbaru = db.get_transaksi(user_id, limit=5)
    
    # Budget
    budgets = db.get_budget(user_id, now.month, now.year)
    
    return render_template('dashboard.html', 
                         ringkasan=ringkasan,
                         dompet=dompet,
                         total_saldo=total_saldo,
                         transaksi=transaksi_terbaru,
                         budgets=budgets,
                         bulan=now.month,
                         tahun=now.year,
                         nama_bulan=calendar.month_name[now.month])

@app.route('/transaksi')
@login_required
def transaksi():
    user_id = session['user_id']
    
    # Filter
    tipe = request.args.get('tipe')
    kategori_id = request.args.get('kategori_id', type=int)
    dompet_id = request.args.get('dompet_id', type=int)
    tanggal_mulai = request.args.get('tanggal_mulai')
    tanggal_selesai = request.args.get('tanggal_selesai')
    
    transaksi_list = db.get_transaksi(
        user_id, 
        tipe=tipe,
        kategori_id=kategori_id,
        dompet_id=dompet_id,
        tanggal_mulai=tanggal_mulai,
        tanggal_selesai=tanggal_selesai
    )
    
    kategori = db.get_kategori(user_id)
    dompet = db.get_dompet(user_id)
    
    return render_template('transaksi.html',
                         transaksi=transaksi_list,
                         kategori=kategori,
                         dompet=dompet,
                         filter_tipe=tipe,
                         filter_kategori=kategori_id,
                         filter_dompet=dompet_id)

@app.route('/api/transaksi', methods=['POST'])
@login_required
def api_tambah_transaksi():
    try:
        data = request.get_json()
        user_id = session['user_id']
        
        transaksi_id = db.add_transaksi(
            user_id=user_id,
            tipe=data['tipe'],
            jumlah=float(data['jumlah']),
            kategori_id=int(data['kategori_id']),
            dompet_id=int(data['dompet_id']),
            deskripsi=data.get('deskripsi', ''),
            tanggal=data['tanggal']
        )
        
        return jsonify({'success': True, 'id': transaksi_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/transaksi/<int:id>', methods=['DELETE'])
@login_required
def api_hapus_transaksi(id):
    try:
        user_id = session['user_id']
        if db.delete_transaksi(id, user_id):
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Transaksi tidak ditemukan'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/dompet')
@login_required
def dompet():
    user_id = session['user_id']
    dompet_list = db.get_dompet(user_id)
    return render_template('dompet.html', dompet=dompet_list)

@app.route('/api/dompet', methods=['POST'])
@login_required
def api_tambah_dompet():
    try:
        data = request.get_json()
        user_id = session['user_id']
        
        dompet_id = db.add_dompet(
            nama=data['nama'],
            tipe=data['tipe'],
            icon=data.get('icon', '💳'),
            warna=data.get('warna', '#2196F3'),
            user_id=user_id
        )
        
        return jsonify({'success': True, 'id': dompet_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/kategori')
@login_required
def kategori():
    user_id = session['user_id']
    kategori_list = db.get_kategori(user_id)
    return render_template('kategori.html', kategori=kategori_list)

@app.route('/api/kategori', methods=['POST'])
@login_required
def api_tambah_kategori():
    try:
        data = request.get_json()
        user_id = session['user_id']
        
        kategori_id = db.add_kategori(
            nama=data['nama'],
            tipe=data['tipe'],
            icon=data.get('icon', '💰'),
            warna=data.get('warna', '#4CAF50'),
            user_id=user_id
        )
        
        return jsonify({'success': True, 'id': kategori_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/budget')
@login_required
def budget():
    user_id = session['user_id']
    now = datetime.now()
    
    bulan = request.args.get('bulan', now.month, type=int)
    tahun = request.args.get('tahun', now.year, type=int)
    
    budgets = db.get_budget(user_id, bulan, tahun)
    kategori = db.get_kategori(user_id, tipe='pengeluaran')
    
    return render_template('budget.html',
                         budgets=budgets,
                         kategori=kategori,
                         bulan=bulan,
                         tahun=tahun,
                         nama_bulan=calendar.month_name[bulan])

@app.route('/api/budget', methods=['POST'])
@login_required
def api_set_budget():
    try:
        data = request.get_json()
        user_id = session['user_id']
        
        db.set_budget(
            user_id=user_id,
            kategori_id=int(data['kategori_id']),
            bulan=int(data['bulan']),
            tahun=int(data['tahun']),
            jumlah=float(data['jumlah'])
        )
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/laporan')
@login_required
def laporan():
    user_id = session['user_id']
    now = datetime.now()
    
    bulan = request.args.get('bulan', now.month, type=int)
    tahun = request.args.get('tahun', now.year, type=int)
    
    ringkasan = db.get_ringkasan_bulanan(user_id, bulan, tahun)
    statistik_tahun = db.get_statistik_tahunan(user_id, tahun)
    
    return render_template('laporan.html',
                         ringkasan=ringkasan,
                         statistik=statistik_tahun,
                         bulan=bulan,
                         tahun=tahun,
                         nama_bulan=calendar.month_name[bulan])

@app.route('/api/chart/bulanan')
@login_required
def api_chart_bulanan():
    user_id = session['user_id']
    bulan = request.args.get('bulan', datetime.now().month, type=int)
    tahun = request.args.get('tahun', datetime.now().year, type=int)
    
    ringkasan = db.get_ringkasan_bulanan(user_id, bulan, tahun)
    
    # Buat chart
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Pie chart pengeluaran per kategori
    if ringkasan['pengeluaran_kategori']:
        labels = [k['nama'] for k in ringkasan['pengeluaran_kategori']]
        sizes = [k['total'] for k in ringkasan['pengeluaran_kategori']]
        colors_list = [k['warna'] for k in ringkasan['pengeluaran_kategori']]
        
        ax1.pie(sizes, labels=labels, colors=colors_list, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Pengeluaran per Kategori')
    
    # Bar chart trend harian
    if ringkasan['trend_harian']:
        tanggal = [t['tanggal'][-2:] for t in ringkasan['trend_harian']]
        pemasukan = [t['pemasukan'] for t in ringkasan['trend_harian']]
        pengeluaran = [t['pengeluaran'] for t in ringkasan['trend_harian']]
        
        x = range(len(tanggal))
        width = 0.35
        
        ax2.bar([i - width/2 for i in x], pemasukan, width, label='Pemasukan', color='#4CAF50')
        ax2.bar([i + width/2 for i in x], pengeluaran, width, label='Pengeluaran', color='#F44336')
        
        ax2.set_xlabel('Tanggal')
        ax2.set_ylabel('Jumlah (Rp)')
        ax2.set_title('Trend Harian')
        ax2.set_xticks(x)
        ax2.set_xticklabels(tanggal, rotation=45)
        ax2.legend()
    
    plt.tight_layout()
    
    # Simpan ke buffer
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    plt.close()
    
    graphic = base64.b64encode(image_png).decode('utf-8')
    return jsonify({'chart': graphic})

@app.route('/export/pdf')
@login_required
def export_pdf():
    user_id = session['user_id']
    now = datetime.now()
    bulan = request.args.get('bulan', now.month, type=int)
    tahun = request.args.get('tahun', now.year, type=int)
    
    ringkasan = db.get_ringkasan_bulanan(user_id, bulan, tahun)
    transaksi = db.get_transaksi(user_id, tanggal_mulai=f'{tahun}-{bulan:02d}-01', 
                                tanggal_selesai=f'{tahun}-{bulan:02d}-{calendar.monthrange(tahun, bulan)[1]}')
    
    # Buat PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []
    
    # Judul
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=1  # Center
    )
    elements.append(Paragraph(f'Laporan Keuangan - {calendar.month_name[bulan]} {tahun}', title_style))
    elements.append(Spacer(1, 20))
    
    # Ringkasan
    summary_data = [
        ['Ringkasan', ''],
        ['Total Pemasukan', f'Rp {ringkasan["pemasukan"]:,.0f}'],
        ['Total Pengeluaran', f'Rp {ringkasan["pengeluaran"]:,.0f}'],
        ['Saldo', f'Rp {ringkasan["saldo"]:,.0f}']
    ]
    
    summary_table = Table(summary_data, colWidths=[200, 200])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4CAF50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))
    
    # Tabel Transaksi
    if transaksi:
        elements.append(Paragraph('Detail Transaksi', styles['Heading2']))
        elements.append(Spacer(1, 10))
        
        transaksi_data = [['Tanggal', 'Tipe', 'Kategori', 'Jumlah', 'Deskripsi']]
        for t in transaksi:
            transaksi_data.append([
                t['tanggal'],
                t['tipe'].title(),
                t['kategori_nama'],
                f'Rp {t["jumlah"]:,.0f}',
                t['deskripsi'] or '-'
            ])
        
        transaksi_table = Table(transaksi_data, colWidths=[80, 70, 90, 100, 160])
        transaksi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2196F3')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 10)
        ]))
        elements.append(transaksi_table)
    
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'laporan_keuangan_{bulan}_{tahun}.pdf',
        mimetype='application/pdf'
    )

@app.route('/export/excel')
@login_required
def export_excel():
    user_id = session['user_id']
    now = datetime.now()
    bulan = request.args.get('bulan', now.month, type=int)
    tahun = request.args.get('tahun', now.year, type=int)
    
    transaksi = db.get_transaksi(user_id, tanggal_mulai=f'{tahun}-{bulan:02d}-01', 
                                tanggal_selesai=f'{tahun}-{bulan:02d}-{calendar.monthrange(tahun, bulan)[1]}')
    
    # Buat DataFrame
    data = []
    for t in transaksi:
        data.append({
            'Tanggal': t['tanggal'],
            'Tipe': t['tipe'],
            'Kategori': t['kategori_nama'],
            'Dompet': t['dompet_nama'],
            'Jumlah': t['jumlah'],
            'Deskripsi': t['deskripsi']
        })
    
    df = pd.DataFrame(data)
    
    # Buat Excel
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Transaksi', index=False)
        
        # Get workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['Transaksi']
        
        # Adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'transaksi_{bulan}_{tahun}.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

# API Routes untuk mendapatkan data kategori dan dompet
@app.route('/api/kategori')
@login_required
def api_get_kategori():
    user_id = session['user_id']
    tipe = request.args.get('tipe')
    kategori = db.get_kategori(user_id, tipe)
    return jsonify(kategori)

@app.route('/api/dompet')
@login_required
def api_get_dompet():
    user_id = session['user_id']
    dompet = db.get_dompet(user_id)
    return jsonify(dompet)

if __name__ == '__main__':
    # Buat folder exports jika belum ada
    if not os.path.exists('exports'):
        os.makedirs('exports')
    
    # Jalankan server
    app.run(host='0.0.0.0', port=5000, debug=True)
