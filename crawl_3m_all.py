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
MAIN_URL = 'https://www.3m.com.vn/3M/vi_VN/p/'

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
    """Crawl trang chính để lấy danh sách danh mục"""
    print("Crawling main page to get categories...")
    soup = get_soup(MAIN_URL)
    if not soup:
        return []
    
    categories = []
    # Tìm các liên kết danh mục, giả sử trong thẻ <a> với href chứa /p/c/
    category_links = soup.find_all('a', href=re.compile(r'/p/c/'))
    
    for link in category_links:
        category_name = link.get_text(strip=True)
        href = link['href']
        if href.startswith('/'):
            category_url = 'https://www.3m.com.vn' + href
        else:
            category_url = href
        categories.append((category_name, category_url))
    
    # Loại bỏ trùng lặp nếu có
    unique_categories = list(set(categories))
    return unique_categories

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
    # Crawl danh sách danh mục từ trang chính
    categories = crawl_main_page()
    print(f"Tìm thấy {len(categories)} danh mục.")
    
    all_products = []
    
    # Crawl từng danh mục
    for category_name, url in categories:
        category_products = crawl_category(url, category_name)
        all_products.extend(category_products)
        print(f"Đã crawl {len(category_products)} sản phẩm từ {category_name}")
        time.sleep(1)  # Delay giữa các danh mục
    
    print(f"Tổng số sản phẩm thu thập: {len(all_products)}")
    
    # Crawl chi tiết cho tất cả sản phẩm (có thể giới hạn để tránh quá tải)
    print("Crawling detailed information for products...")
    for i, product in enumerate(all_products):
        if product.get('url'):
            details = crawl_detailed_product(product['url'])
            product.update(details)
            if (i + 1) % 50 == 0:  # In tiến trình mỗi 50 sản phẩm
                print(f"Đã crawl chi tiết {i + 1}/{len(all_products)} sản phẩm")
            time.sleep(0.5)  # Delay nhỏ để tránh bị chặn
    
    # Xuất ra CSV
    try:
        with open('3m_all_products.csv', 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['name', 'url', 'image', 'code_3m', 'old_code', 'upc', 'category', 'description', 'specifications', 'price', 'meta_description']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for product in all_products:
                writer.writerow(product)
        print(f"Đã crawl {len(all_products)} sản phẩm và lưu vào 3m_all_products.csv")
    except PermissionError:
        print("Lỗi ghi file CSV. Có thể file đang được mở. Sử dụng tên file khác.")
        with open('3m_all_products_backup.csv', 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['name', 'url', 'image', 'code_3m', 'old_code', 'upc', 'category', 'description', 'specifications', 'price', 'meta_description']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for product in all_products:
                writer.writerow(product)
        print(f"Đã crawl {len(all_products)} sản phẩm và lưu vào 3m_all_products_backup.csv")

if __name__ == '__main__':
    main()
