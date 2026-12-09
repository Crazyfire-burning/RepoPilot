package com.demo;

import com.demo.service.UserService;

/**
 * Java 测试样例入口。
 */
public class App {
    public static void main(String[] args) {
        UserService service = new UserService();
        System.out.println(service.login("alice", "secret"));
    }
}
