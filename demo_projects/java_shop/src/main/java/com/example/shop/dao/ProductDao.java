package com.example.shop.dao;

import com.example.shop.model.Product;
import java.util.List;

/**
 * 商品数据访问对象（示例内存实现）。
 */
public class ProductDao {
    private final List<Product> products = List.of(
        new Product("键盘", 299.0),
        new Product("鼠标", 99.0)
    );

    public List<Product> findAll() {
        return products;
    }

    public Product findByName(String name) {
        for (Product product : products) {
            if (product.getName().equals(name)) {
                return product;
            }
        }
        return null;
    }
}
