package com.example.shop.service;

import com.example.shop.dao.ProductDao;
import com.example.shop.model.Product;
import java.util.List;

/**
 * 订单业务逻辑。
 */
public class OrderService {
    private final ProductDao productDao;

    public OrderService(ProductDao productDao) {
        this.productDao = productDao;
    }

    public double calculateTotal(int quantity) {
        List<Product> products = productDao.findAll();
        double total = 0.0;
        for (Product product : products) {
            total += product.getPrice() * quantity;
        }
        return total;
    }

    public double applyDiscount(double total, double percent) {
        return total * (100 - percent) / 100;
    }
}
