package com.example.shop;

import com.example.shop.controller.OrderController;
import com.example.shop.dao.ProductDao;
import com.example.shop.service.OrderService;

/**
 * 应用入口。
 */
public class Application {
    public static void main(String[] args) {
        ProductDao dao = new ProductDao();
        OrderService service = new OrderService(dao);
        OrderController controller = new OrderController(service);
        System.out.println(controller.orderSummary(2));
    }
}
