package com.example.shop.controller;

import com.example.shop.service.OrderService;

/**
 * 订单控制器：组合业务服务并输出摘要。
 */
public class OrderController {
    private final OrderService orderService;

    public OrderController(OrderService orderService) {
        this.orderService = orderService;
    }

    public String orderSummary(int quantity) {
        double total = orderService.calculateTotal(quantity);
        double payable = orderService.applyDiscount(total, 10);
        return "总价=" + total + "，应付=" + payable;
    }
}
