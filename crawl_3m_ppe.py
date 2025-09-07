import requests
from bs4 import BeautifulSoup
import csv
import time
import re

# Headers để giả lập trình duyệt
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

# URL chính
MAIN_URL = 'https://www.3m.com.vn/3M/vi_VN/p/c/ppe/'

# Danh sách các danh mục con từ trang chính
SUBCATEGORIES = [
    'respiratory-protection',
    'hearing-protection',
    'head-face-protection',
    'eye-protection',
    'apparel',
    'fall-protection'
]

def get_soup(url):
    """Lấy BeautifulSoup object từ URL"""
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'html.parser')
    except requests.RequestException as e:
        print(f"Lỗi khi truy cập {url}: {e}")
        return None

def extract_product_info(product_div):
    """Trích xuất thông tin sản phẩm từ thẻ div"""
    info = {}
    
    # Tìm thẻ <a> với href chứa /p/d/ (liên kết sản phẩm)
    link_tag = product_div.find('a', href=re.compile(r'/p/d/'))
    if link_tag:
        info['name'] = link_tag.get_text(strip=True)
        href = link_tag['href']
        if href.startswith('/'):
            info['url'] = 'https://www.3m.com.vn' + href
        else:
            info['url'] = href
    
    # Hình ảnh
    img_tag = product_div.find('img')
    if img_tag:
        src = img_tag.get('src', '')
        if src.startswith('/'):
            info['image'] = 'https://www.3m.com.vn' + src
        else:
            info['image'] = src
    
    # Trích xuất mã từ text của div
    text = product_div.get_text()
    code_match = re.search(r'Mã sản phẩm 3M\s*(\d+)', text)
    if code_match:
        info['code_3m'] = code_match.group(1)
    
    old_code_match = re.search(r'Mã sản phẩm cũ\s*([^\n]+)', text)
    if old_code_match:
        info['old_code'] = old_code_match.group(1).strip()
    
    upc_match = re.search(r'UPC\s*([^\n]+)', text)
    if upc_match:
        info['upc'] = upc_match.group(1).strip()
    
    return info if info.get('name') else None

def crawl_category(url, category_name):
    """Crawl một danh mục và trả về danh sách sản phẩm, xử lý phân trang"""
    print(f"Crawling category: {category_name} - {url}")
    all_products = []
    current_url = url
    
    while current_url:
        soup = get_soup(current_url)
        if not soup:
            break
        
        products = []
        # Tìm tất cả thẻ <a> với href chứa /p/d/
        product_links = soup.find_all('a', href=re.compile(r'/p/d/'))
        
        for link in product_links:
            # Lấy div cha chứa link
            product_div = link.find_parent('div')
            if product_div:
                product_info = extract_product_info(product_div)
                if product_info:
                    product_info['category'] = category_name
                    products.append(product_info)
        
        all_products.extend(products)
        
        # Tìm trang tiếp theo
        next_link = soup.find('a', class_=re.compile(r'next|pagination-next'))
        if next_link and next_link.get('href'):
            next_href = next_link['href']
            if next_href.startswith('/'):
                current_url = 'https://www.3m.com.vn' + next_href
            else:
                current_url = next_href
            time.sleep(1)  # Delay giữa các trang
        else:
            current_url = None  # Không có trang tiếp theo
    
    return all_products

def crawl_main_page():
    """Crawl trang chính để lấy sản phẩm và danh mục, xử lý phân trang"""
    print("Crawling main page...")
    all_products = []
    current_url = MAIN_URL
    
    while current_url:
        soup = get_soup(current_url)
        if not soup:
            break
        
        products = []
        # Tìm tất cả thẻ <a> với href chứa /p/d/
        product_links = soup.find_all('a', href=re.compile(r'/p/d/'))
        
        for link in product_links:
            product_div = link.find_parent('div')
            if product_div:
                product_info = extract_product_info(product_div)
                if product_info:
                    product_info['category'] = 'main'
                    products.append(product_info)
        
        all_products.extend(products)
        
        # Tìm trang tiếp theo
        next_link = soup.find('a', class_=re.compile(r'next|pagination-next'))
        if next_link and next_link.get('href'):
            next_href = next_link['href']
            if next_href.startswith('/'):
                current_url = 'https://www.3m.com.vn' + next_href
            else:
                current_url = next_href
            time.sleep(1)
        else:
            current_url = None
    
    # Lấy danh sách danh mục con
    subcategories = []
    for sub in SUBCATEGORIES:
        sub_url = f'https://www.3m.com.vn/3M/vi_VN/p/c/ppe/{sub}/'
        subcategories.append((sub, sub_url))
    
    return all_products, subcategories

def crawl_detailed_product(url):
    """Crawl chi tiết sản phẩm từ URL"""
    soup = get_soup(url)
    if not soup:
        return {}
    
    details = {}
    # Trích xuất mô tả
    desc_tag = soup.find('div', class_=re.compile(r'description|desc'))
    if desc_tag:
        details['description'] = desc_tag.get_text(strip=True)
    
    # Trích xuất thông số kỹ thuật
    spec_tag = soup.find('div', class_=re.compile(r'spec|technical|detail'))
    if spec_tag:
        details['specifications'] = spec_tag.get_text(strip=True)
    
    # Trích xuất giá (nếu có)
    price_tag = soup.find('span', class_=re.compile(r'price'))
    if price_tag:
        details['price'] = price_tag.get_text(strip=True)
    
    # Trích xuất thêm thông tin từ meta tags hoặc structured data
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    if meta_desc:
        details['meta_description'] = meta_desc.get('content', '')
    
    return details

def main():
    all_products = []
    
    # Crawl trang chính
    main_products, subcategories = crawl_main_page()
    all_products.extend(main_products)
    
    # Crawl các danh mục con
    for category_name, url in subcategories:
        category_products = crawl_category(url, category_name)
        all_products.extend(category_products)
        time.sleep(1)  # Delay để tránh bị chặn
    
    # Crawl chi tiết cho tất cả sản phẩm (có thể giới hạn để tránh quá tải)
    print("Crawling detailed information for products...")
    for i, product in enumerate(all_products):
        if product.get('url'):
            details = crawl_detailed_product(product['url'])
            product.update(details)
            if (i + 1) % 10 == 0:  # In tiến trình mỗi 10 sản phẩm
                print(f"Đã crawl chi tiết {i + 1}/{len(all_products)} sản phẩm")
            time.sleep(0.5)  # Delay nhỏ để tránh bị chặn
    
    # Xuất ra CSV
    try:
        with open('3m_ppe_products.csv', 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['name', 'url', 'image', 'code_3m', 'old_code', 'upc', 'category', 'description', 'specifications', 'price', 'meta_description']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for product in all_products:
                writer.writerow(product)
        print(f"Đã crawl {len(all_products)} sản phẩm và lưu vào 3m_ppe_products.csv")
    except PermissionError:
        print("Lỗi ghi file CSV. Có thể file đang được mở. Sử dụng tên file khác.")
        with open('3m_ppe_products_backup.csv', 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['name', 'url', 'image', 'code_3m', 'old_code', 'upc', 'category', 'description', 'specifications', 'price', 'meta_description']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for product in all_products:
                writer.writerow(product)
        print(f"Đã crawl {len(all_products)} sản phẩm và lưu vào 3m_ppe_products_backup.csv")

if __name__ == '__main__':
    main()
