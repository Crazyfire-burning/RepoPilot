package com.demo.service;

import com.demo.model.User;

/**
 * 用户服务。
 */
public class UserService {
    private final User user = new User("alice", "secret");

    public UserService() {
    }

    public boolean login(String username, String password) {
        return user.getUsername().equals(username) && user.getPassword().equals(password);
    }
}
